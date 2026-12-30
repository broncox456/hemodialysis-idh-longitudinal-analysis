"""Aggregate-only longitudinal analysis of dialysis sessions. No row-level output."""
from __future__ import annotations
import argparse, json, unicodedata, warnings
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import statsmodels.api as sm
from statsmodels.genmod.cov_struct import Exchangeable
from sklearn.cluster import KMeans
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss, silhouette_score, adjusted_rand_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LogisticRegression
from threadpoolctl import threadpool_limits
import importlib.metadata as metadata

SEED = 123
MIN_PATIENTS = 5
BOOT = 1000
BP_COLS = ["ta_sistolica_30min","ta_sistolica_60min","ta_sistolica_90min","ta_sistolica_120min","ta_sistolica_final"]
PRIMARY_FEATURES = ["age10","male","pre_sbp10","planned_uf10","hb_gdl","catheter","fevi_reducida","infeccion_3m"]
NADIR_FEATURES = ["pre_sbp10","planned_uf10","age10","catheter"]

def canon(x):
    if pd.isna(x): return ""
    return " ".join("".join(c for c in unicodedata.normalize("NFKD",str(x).strip().upper()) if not unicodedata.combining(c)).split())

def access(x):
    key=canon(x)
    return {"CATETER PERMANENTE":"permanent_catheter","CATETER TRANSITORIO":"temporary_catheter",
            "FAV":"fistula","FISTULA":"fistula","FISTULA ARTERIOVENOSA":"fistula"}.get(key,"unknown")

def binary(series):
    v=pd.to_numeric(series,errors="coerce")
    if ((series.notna()) & (~v.isin([0,1]))).any():
        raise ValueError("Invalid nonbinary source value")
    return v.astype(float)

def load(path):
    raw=pd.read_excel(path,sheet_name=0)
    raw.columns=[str(c).strip().lower() for c in raw.columns]
    req={"id_paciente","fecha","probable_idh","sexo","edad","hb_gdl","fevi_reducida","infeccion_3m",
         "acceso_vascular","idwg_kg","ufr_ml_kg_h","uf_programada_ml","peso_seco_kg","duracion_sesion_min",
         "ta_sistolica_pre","ta_diastolica_pre","ta_diastolica_90min","min_sys","drop_sys_max","bolo_salino"}|set(BP_COLS)
    if not req.issubset(raw.columns): raise ValueError("Required columns are missing")
    duplicate_exact=int(raw.duplicated().sum())
    df=raw.drop_duplicates().copy()
    if df[["id_paciente","fecha"]].isna().any().any() or df.duplicated(["id_paciente","fecha"]).any():
        raise ValueError("Missing or duplicate patient/session key; resolve privately")
    # Raw patient code/date are never written to an output.
    df["recorded_idh"]=binary(df.probable_idh)
    for c in ["fevi_reducida","infeccion_3m","bolo_salino"]:
        df[c]=binary(df[c])
    num=["edad","hb_gdl","idwg_kg","ufr_ml_kg_h","uf_programada_ml","peso_seco_kg","duracion_sesion_min",
         "ta_sistolica_pre","ta_diastolica_pre","ta_diastolica_90min","min_sys","drop_sys_max"]+BP_COLS
    for c in num: df[c]=pd.to_numeric(df[c],errors="coerce")
    if (df.peso_seco_kg<=0).any() or (df.duracion_sesion_min<=0).any() or (df.uf_programada_ml<0).any():
        raise ValueError("Invalid weight, duration, or programmed UF")
    df["access"]=df.acceso_vascular.map(access)
    df["catheter"]=df.access.map({"permanent_catheter":1.,"temporary_catheter":1.,"fistula":0.})
    df["male"]=df.sexo.map(canon).map({"M":1.,"MASCULINO":1.,"MALE":1.,"F":0.,"FEMENINO":0.,"FEMALE":0.})
    df["age10"]=df.edad/10
    df["pre_sbp10"]=df.ta_sistolica_pre/10
    df["planned_uf10"]=df.uf_programada_ml/df.peso_seco_kg/10
    df["calculated_recorded_ufr"]=df.uf_programada_ml/(df.peso_seco_kg*df.duracion_sesion_min/60)
    # Require all scheduled intradialytic readings for a negative nadir label.
    readings=df[BP_COLS]
    nadir=readings.min(axis=1,skipna=True)
    df["nadir_sbp"]=nadir
    df["nadir90"]=np.where(nadir<90,1.,np.where(readings.notna().all(axis=1),0.,np.nan))
    df["drop_sbp"]=df.ta_sistolica_pre-nadir
    df["map_drop90"]=(df.ta_sistolica_pre+2*df.ta_diastolica_pre)/3-(df.ta_sistolica_90min+2*df.ta_diastolica_90min)/3
    df["historical_complete"]=df[["ufr_ml_kg_h","idwg_kg","hb_gdl"]].notna().all(axis=1)
    qc={"raw_sessions":len(raw),"duplicate_exact":duplicate_exact,"unique_sessions":len(df),"unique_patients":df.id_paciente.nunique(),
        "missing_recorded_flag":int(df.recorded_idh.isna().sum()),"missing_nadir_endpoint":int(df.nadir90.isna().sum()),
        "missing_idwg_sessions":int(df.idwg_kg.isna().sum()),"patients_all_idwg_missing":int(df.groupby("id_paciente").idwg_kg.apply(lambda x:x.isna().all()).sum()),
        "unknown_access_sessions":int(df.catheter.isna().sum()),"unknown_sex_sessions":int(df.male.isna().sum()),
        "stored_min_sys_differs_from_observed_intradialytic_nadir":int((df.min_sys.notna()&nadir.notna()&(df.min_sys!=nadir)).sum()),
        "recorded_ufr_within_0_15_of_programmed_uf_over_observed_duration":int(((df.calculated_recorded_ufr-df.ufr_ml_kg_h).abs()<.15).sum())}
    return df,qc

def save(d,path): pd.DataFrame(d).to_csv(path,index=False)

def rates(df, endpoint, label):
    d=df.dropna(subset=[endpoint])
    g=d.groupby("id_paciente")[endpoint].agg(["count","sum"])
    n=len(g)
    if n<MIN_PATIENTS:
        return {"endpoint":endpoint,"group":label,"patients":n,"suppressed":True}
    total=g["count"].to_numpy(); events=g["sum"].to_numpy()
    rng=np.random.default_rng(SEED)
    idx=rng.integers(0,n,size=(BOOT,n))
    sess=events[idx].sum(axis=1)/total[idx].sum(axis=1)
    pt=(events/total)[idx].mean(axis=1)
    return {"endpoint":endpoint,"group":label,"patients":n,"sessions":int(total.sum()),"events":int(events.sum()),
            "session_rate":events.sum()/total.sum(),"session_CI_low":np.quantile(sess,.025),"session_CI_high":np.quantile(sess,.975),
            "patient_mean_rate":np.mean(events/total),"patient_CI_low":np.quantile(pt,.025),"patient_CI_high":np.quantile(pt,.975),"suppressed":False}

def gee(df,y,features,label):
    d=df.dropna(subset=[y]+features)
    X=sm.add_constant(d[features].astype(float),has_constant="add")
    if np.linalg.matrix_rank(X)<X.shape[1] or d[y].nunique()!=2 or d.id_paciente.nunique()<20:
        return pd.DataFrame([{"model":label,"status":"not_estimable","sessions":len(d),"patients":d.id_paciente.nunique()}])
    attempts=[("exchangeable_bias_reduced",Exchangeable(),"bias_reduced"),("exchangeable_robust",Exchangeable(),"robust"),
              ("independence_robust",sm.cov_struct.Independence(),"robust")]
    for name,cov,ct in attempts:
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                f=sm.GEE(d[y].astype(float),X,groups=d.id_paciente,family=sm.families.Binomial(),cov_struct=cov).fit(cov_type=ct,maxiter=200)
            ci=f.conf_int()
            if not f.converged or not np.isfinite(f.params).all() or not np.isfinite(ci).all().all(): continue
            t=pd.DataFrame({"model":label,"endpoint":y,"status":"converged","covariance":name,"term":f.params.index,
                "log_OR":f.params.values,"OR":np.exp(f.params.values),"CI_low":np.exp(ci.iloc[:,0].values),
                "CI_high":np.exp(ci.iloc[:,1].values),"p":f.pvalues.values,"sessions":len(d),"patients":d.id_paciente.nunique(),
                "events":int(d[y].sum()),"working_correlation":float(np.asarray(f.cov_struct.dep_params).reshape(-1)[0]) if name.startswith("exchangeable") else 0.})
            return t[t.term!="const"]
        except (ValueError,np.linalg.LinAlgError,FloatingPointError): continue
    return pd.DataFrame([{"model":label,"status":"not_converged","sessions":len(d),"patients":d.id_paciente.nunique()}])

def score_historical(df):
    vars=["ufr_ml_kg_h","idwg_kg","hb_gdl","catheter","fevi_reducida","infeccion_3m"]
    complete=df[vars].notna().all(axis=1)
    d=df.loc[complete].copy()
    d["fixed_score"]=2*(d.ufr_ml_kg_h>10).astype(int)+2*(d.idwg_kg>3).astype(int)+(d.hb_gdl<10).astype(int)+d.catheter+2*d.fevi_reducida+d.infeccion_3m
    d["category"]=pd.cut(d.fixed_score,[-1,2,5,np.inf],labels=["low","moderate","high"])
    res=[rates(d[d.category==c],"recorded_idh",str(c)) for c in ["low","moderate","high"]]
    meta={"eligible_sessions":len(d),"excluded_missing":int((~complete).sum()),"patients":d.id_paciente.nunique(),
          "recorded_flag_auc_descriptive":roc_auc_score(d.recorded_idh,d.fixed_score) if d.recorded_idh.notna().all() else None}
    return pd.DataFrame(res),meta

def cv_model(df,y,features):
    d=df.dropna(subset=[y]+features).reset_index(drop=True)
    x=d[features].to_numpy(float); target=d[y].to_numpy(int); groups=d.id_paciente.to_numpy()
    splitter=StratifiedGroupKFold(n_splits=5,shuffle=True,random_state=SEED)
    pred=np.full(len(d),np.nan);base=np.full(len(d),np.nan);folds=[]
    for n,(train,test) in enumerate(splitter.split(x,target,groups),1):
        assert not set(groups[train])&set(groups[test])
        if len(np.unique(target[train]))!=2:raise ValueError("Training fold has single outcome class")
        m=make_pipeline(StandardScaler(),LogisticRegression(C=1.,max_iter=2000,random_state=SEED))
        m.fit(x[train],target[train]);pred[test]=m.predict_proba(x[test])[:,1];base[test]=target[train].mean()
        folds.append({"endpoint":y,"fold":n,"train_patients":len(set(groups[train])),"test_patients":len(set(groups[test])),
                      "test_sessions":len(test),"test_events":int(target[test].sum()),"patient_overlap":0})
    if not np.isfinite(pred).all():raise ValueError("Incomplete held-out predictions")
    def compute(t,p):
        return np.array([roc_auc_score(t,p),average_precision_score(t,p),brier_score_loss(t,p)])
    point=compute(target,pred)
    refs=np.unique(groups);idx=[np.flatnonzero(groups==g) for g in refs]
    rng=np.random.default_rng(SEED);samples=[]
    for _ in range(BOOT):
        ix=np.concatenate([idx[i] for i in rng.integers(0,len(idx),len(idx))])
        if len(np.unique(target[ix]))==2:samples.append(compute(target[ix],pred[ix]))
    ci=np.quantile(np.stack(samples),[.025,.975],axis=0)
    rows=[{"endpoint":y,"metric":m,"value":v,"conditional_CI_low":l,"conditional_CI_high":h,
           "sessions":len(d),"patients":len(refs),"events":int(target.sum())}
          for m,v,l,h in zip(["AUROC","average_precision","Brier"],point,ci[0],ci[1])]
    rows += [{"endpoint":y,"metric":"reference_Brier","value":brier_score_loss(target,base),"sessions":len(d),"patients":len(refs),"events":int(target.sum())},
             {"endpoint":y,"metric":"reference_average_precision","value":average_precision_score(target,base),"sessions":len(d),"patients":len(refs),"events":int(target.sum())},
             {"endpoint":y,"metric":"mean_predicted","value":float(pred.mean()),"sessions":len(d),"patients":len(refs),"events":int(target.sum())}]
    # Descriptive calibration of held-out scores, no confidence claims.
    logit=np.log(np.clip(pred,1e-6,1-1e-6)/(1-np.clip(pred,1e-6,1-1e-6)))
    cal=sm.GLM(target,sm.add_constant(logit),family=sm.families.Binomial()).fit()
    rows += [{"endpoint":y,"metric":"calibration_intercept","value":cal.params[0],"sessions":len(d),"patients":len(refs),"events":int(target.sum())},
             {"endpoint":y,"metric":"calibration_slope","value":cal.params[1],"sessions":len(d),"patients":len(refs),"events":int(target.sum())}]
    return rows,folds

def clustering(df):
    p=df.groupby("id_paciente").agg(recorded_rate=("recorded_idh","mean"),mean_map_drop90=("map_drop90","mean"),
        mean_sbp_drop=("drop_sbp","mean"),mean_recorded_ufr=("ufr_ml_kg_h","mean"),saline_rate=("bolo_salino","mean"),
        sessions=("recorded_idh","count")).dropna()
    feats=["recorded_rate","mean_map_drop90","mean_sbp_drop","mean_recorded_ufr","saline_rate"]
    x=p[feats].to_numpy(float);scale=StandardScaler().fit(x);z=scale.transform(x)
    candidates=[];choices=[]
    for k in (2,3,4):
        km=KMeans(n_clusters=k,n_init=30,random_state=SEED).fit(z)
        minsize=int(np.bincount(km.labels_).min());sil=silhouette_score(z,km.labels_)
        candidates.append({"k":k,"silhouette":sil,"smallest_cluster":minsize,"eligible":minsize>=MIN_PATIENTS})
        if minsize>=MIN_PATIENTS:choices.append((sil,k,km))
    if not choices:return pd.DataFrame(candidates),pd.DataFrame(),{}
    sil,k,km=max(choices,key=lambda t:t[0]);labels=km.labels_
    # Label clusters according to increasing mean flag burden for stable presentation.
    means=pd.DataFrame({"label":labels,"rate":p.recorded_rate.to_numpy()}).groupby("label").rate.mean().sort_values()
    remap={old:i+1 for i,old in enumerate(means.index)};p["cluster"]=[remap[i] for i in labels]
    profile=p.groupby("cluster")[feats+["sessions"]].mean().reset_index()
    profile["patients"]=p.groupby("cluster").size().values
    rng=np.random.default_rng(SEED);ari=[]
    for j in range(200):
        ix=rng.integers(0,len(x),len(x));sc=StandardScaler().fit(x[ix]);km_b=KMeans(n_clusters=k,n_init=20,random_state=SEED+j).fit(sc.transform(x[ix]))
        ari.append(adjusted_rand_score(labels,km_b.predict(sc.transform(x))))
    stability={"selected_k":k,"patients":len(p),"silhouette":sil,"ARI_median":float(np.median(ari)),"ARI_p025":float(np.quantile(ari,.025)),
               "ARI_p975":float(np.quantile(ari,.975))}
    return pd.DataFrame(candidates),profile,stability

def figures(out,rr,models,cv,profiles):
    colors=["#087E8B","#C65D38"]
    a=rr[(rr.group=="all") & (~rr.suppressed)]
    fig,ax=plt.subplots(figsize=(7.8,4.8))
    vals=a.session_rate.to_numpy()*100;yerr=np.vstack([vals-a.session_CI_low.to_numpy()*100,a.session_CI_high.to_numpy()*100-vals])
    ax.bar(["Recorded probable IDH","Observed nadir SBP <90"],vals,color=colors,width=.54)
    ax.errorbar(np.arange(len(vals)),vals,yerr=yerr,fmt="none",color="#343A40",capsize=5)
    for j,v in enumerate(vals):ax.text(j,v+max(yerr[1,j],1)+1,f"{v:.1f}%",ha="center",fontweight="bold")
    ax.set_ylabel("Sessions (%)");ax.set_ylim(0,max(vals+yerr[1])+8);ax.set_title("Recorded flag vs observed low systolic pressure",pad=13)
    ax.spines[["top","right"]].set_visible(False);ax.grid(axis="y",alpha=.15);fig.tight_layout();fig.savefig(out/"endpoint_rates.png",dpi=180);plt.close(fig)
    a=models[(models.model=="recorded_flag_primary")&(models.status=="converged")].copy()
    if not a.empty:
        labels={"age10":"Age, per 10 years","male":"Male (vs female)","pre_sbp10":"Pre-session SBP, per 10 mm Hg","planned_uf10":"Programmed UF, per 10 mL/kg","hb_gdl":"Hb, per g/dL","catheter":"Catheter vs fistula","fevi_reducida":"Reduced LVEF","infeccion_3m":"Recorded infection"}
        y=np.arange(len(a))
        fig,ax=plt.subplots(figsize=(9,5.5));ax.errorbar(a.OR,y,xerr=np.vstack([a.OR-a.CI_low,a.CI_high-a.OR]),fmt="o",color="#087E8B",capsize=4)
        ax.axvline(1,ls="--",color="#72787F");ax.set_xscale("log");ax.set_yticks(y,[labels.get(t,t) for t in a.term]);ax.invert_yaxis()
        ax.set_xlabel("Odds ratio (log scale, 95% CI)");ax.set_title("Recorded probable IDH: patient-clustered association model",pad=12)
        ax.spines[["top","right"]].set_visible(False);ax.grid(axis="x",alpha=.2);fig.tight_layout();fig.savefig(out/"gee_forest.png",dpi=180);plt.close(fig)
    a=cv[cv.metric.isin(["AUROC","Brier","reference_Brier"])].pivot(index="endpoint",columns="metric",values="value")
    fig,axes=plt.subplots(1,2,figsize=(8.7,4.2));labels=["Observed nadir" if x=="nadir90" else "Recorded flag" for x in a.index]
    axes[0].bar(labels,a.AUROC,color=colors);axes[0].axhline(.5,color="#767676",ls="--");axes[0].set_ylim(0,1);axes[0].set_title("Held-out AUROC")
    pos=np.arange(len(a));axes[1].bar(pos-.15,a.Brier,width=.3,label="Model",color=colors[0]);axes[1].bar(pos+.15,a.reference_Brier,width=.3,label="Prevalence",color="#9EA7AF");axes[1].set_xticks(pos,labels);axes[1].set_title("Brier score (lower is better)");axes[1].legend(frameon=False)
    for ax in axes: ax.spines[["top","right"]].set_visible(False);ax.grid(axis="y",alpha=.15)
    fig.suptitle("Five-fold validation holding out whole patients");fig.tight_layout();fig.savefig(out/"held_out_validation.png",dpi=180);plt.close(fig)
    if not profiles.empty:
        v=profiles[["recorded_rate","saline_rate"]]*100;pos=np.arange(len(v))
        fig,ax=plt.subplots(figsize=(7.4,4.5));ax.bar(pos-.18,v.recorded_rate,.36,label="Recorded flag",color=colors[0]);ax.bar(pos+.18,v.saline_rate,.36,label="Saline rescue",color=colors[1]);ax.set_xticks(pos,[f"Cluster {c} (n={n})" for c,n in zip(profiles.cluster,profiles.patients)]);ax.set_ylabel("Mean patient-level rate (%)");ax.set_title("Exploratory, outcome-defined patient groups",pad=36);ax.legend(frameon=False,loc="lower center",bbox_to_anchor=(0.5,1.01),ncol=2)
        ax.spines[["top","right"]].set_visible(False);ax.grid(axis="y",alpha=.15);fig.tight_layout();fig.savefig(out/"cluster_profiles.png",dpi=180);plt.close(fig)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--input",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--source-label",choices=["local-clinical","synthetic","historical-simulation"],required=True)
    args=parser.parse_args()
    out=args.output
    if out.exists() and any(out.iterdir()):raise ValueError("Choose empty output directory")
    out.mkdir(parents=True,exist_ok=True)
    if args.source_label=="synthetic" and "synthetic" not in out.name.lower():
        raise ValueError("Synthetic results must be distinctly labeled")
    df,qc=load(args.input)
    qc["source_label"]=args.source_label
    save([qc],out/"data_quality.csv")
    rates_rows=[rates(df,e,"all") for e in ["recorded_idh","nadir90"]]
    rates_rows.append(rates(df[df.historical_complete],"recorded_idh","historical_complete_case"))
    for g in ["fistula","permanent_catheter","temporary_catheter","unknown"]:
        d=df[df.access==g]
        if len(d):rates_rows.extend(rates(d,e,g) for e in ["recorded_idh","nadir90"])
    rr=pd.DataFrame(rates_rows);save(rr,out/"rates.csv")
    both=df.dropna(subset=["recorded_idh","nadir90"])
    ct=pd.crosstab(both.recorded_idh,both.nadir90).reindex(index=[0.,1.],columns=[0.,1.],fill_value=0)
    save([{"recorded_flag":int(i),"nadir90":int(j),"sessions":int(ct.loc[i,j])} for i in ct.index for j in ct.columns],out/"endpoint_agreement.csv")
    save([{"access":a,"sessions":len(d),"patients":d.id_paciente.nunique()} for a,d in df.groupby("access")],out/"vascular_access.csv")
    m=pd.concat([gee(df,"recorded_idh",PRIMARY_FEATURES,"recorded_flag_primary"),gee(df,"recorded_idh",PRIMARY_FEATURES+["idwg_kg"],"recorded_flag_complete_case_idwg"),
                 gee(df,"nadir90",NADIR_FEATURES,"nadir90_reduced")],ignore_index=True)
    save(m,out/"gee_models.csv")
    sr,smry=score_historical(df);save(sr,out/"historical_score_categories.csv");save([smry],out/"historical_score_summary.csv")
    rows=[];folds=[]
    for y,feat in [("recorded_idh",PRIMARY_FEATURES),("nadir90",NADIR_FEATURES)]:
        r,f=cv_model(df,y,feat);rows+=r;folds+=f
    cv=pd.DataFrame(rows);save(cv,out/"grouped_cv_metrics.csv");save(folds,out/"grouped_cv_folds.csv")
    c,profile,stability=clustering(df);save(c,out/"cluster_candidates.csv");save(profile,out/"cluster_aggregate_profiles.csv");save([stability],out/"cluster_stability.csv")
    figures(out,rr,m,cv,profile)
    versions={p:metadata.version(p) for p in ["pandas","numpy","openpyxl","matplotlib","statsmodels","scikit-learn","scipy","patsy","threadpoolctl"]}
    (out/"versions.json").write_text(json.dumps({"source_label":args.source_label,"versions":versions,"random_seed":SEED},indent=2),encoding="utf-8")
    print("AGGREGATE_ANALYSIS_COMPLETE",args.source_label)
if __name__=="__main__":
    with threadpool_limits(limits=1):
        main()
