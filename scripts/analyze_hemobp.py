"""Clinical HEMOBP analysis of subsequent observed SBP <90.
Patient/session keys and predictions remain in memory. No individual rows saved.
"""
from __future__ import annotations
import argparse,hashlib,json
from pathlib import Path
import numpy as np,pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import statsmodels.api as sm
from sklearn.model_selection import GroupShuffleSplit
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss,roc_curve
from threadpoolctl import threadpool_limits
import importlib.metadata as metadata
from analyze_idh import load
SEED=123
FILES={"d1.csv":("https://ndownloader.figshare.com/files/15142151","7db3b48bae2c73e3ecd731dbcd452233"),
       "vip.csv":("https://ndownloader.figshare.com/files/15142157","ff1589610cf7aa3b3e01ba979b6bdc44"),
       "idp.csv":("https://ndownloader.figshare.com/files/15142154","31d269f59bf4acc719f392ad9164d08a")}
KEY=["pid","day"]
BASE=["baseline_sbp"]
MORE=["baseline_sbp","baseline_dbp","age","male","diabetes","weight_excess_pct"]
def save(x,out,n):pd.DataFrame(x).to_csv(out/n,index=False)
def digest(p):
 h=hashlib.md5()
 with p.open("rb") as f:
  while b:=f.read(1024*1024):h.update(b)
 return h.hexdigest()
def cohort(data,out):
 for n,(u,md5) in FILES.items():
  if digest(data/n)!=md5:raise ValueError("Source MD5 differs; verify version")
 save([{"file":n,"source_url":u,"md5":md5,"doi":"10.6084/m9.figshare.6260654.v3"} for n,(u,md5) in FILES.items()],out,"source_manifest.csv")
 d=pd.read_csv(data/"d1.csv",usecols=["pid","keyindate","weightstart","dryweight"])
 v=pd.read_csv(data/"vip.csv",usecols=["pid","datatime","measuretime","sbp","dbp","time"],
  dtype={"pid":"int32","measuretime":"int32","sbp":"int16","dbp":"int16","time":"int32"})
 demo=pd.read_csv(data/"idp.csv",usecols=["pid","gender","birthday","DM"])
 if demo.pid.duplicated().any():raise ValueError("Ambiguous demographics")
 flow=[]
 def add(stage,sessions,patients=None):flow.append({"stage":stage,"records_or_sessions":int(sessions),"patients":None if patients is None else int(patients)})
 add("source_dialysis_records",len(d),d.pid.nunique());add("source_machine_measurements",len(v),v.pid.nunique())
 d["day"]=d.keyindate.str.slice(0,10);v["day"]=v.datatime.str.slice(0,10)
 d=d.dropna(subset=["day"])
 d=d[~d.duplicated(KEY,keep=False)][KEY+["weightstart","dryweight"]]
 add("unique_dialysis_patient_days",len(d),d.pid.nunique())
 v=v.merge(d[KEY],on=KEY,how="inner",validate="many_to_one")
 v=v.sort_values(KEY+["datatime","measuretime"],kind="mergesort")
 first=v.drop_duplicates(KEY,keep="first")[KEY+["datatime","time","sbp","dbp"]].rename(
  columns={"datatime":"baseline_timestamp","time":"baseline_elapsed","sbp":"baseline_sbp","dbp":"baseline_dbp"})
 add("matched_unique_machine_patient_days",len(first),first.pid.nunique())
 b=first[first.baseline_elapsed.between(0,15)&first.baseline_sbp.between(90,200)].copy()
 add("eligible_initial_sbp_and_time",len(b),b.pid.nunique())
 # A positive machine time sequence that falls >15 min may indicate a reset.
 positive=v[v.time.gt(0)].copy()
 positive["delta"]=positive.groupby(KEY,sort=False).time.diff()
 reset=positive.loc[positive.delta.lt(-15),KEY].drop_duplicates()
 b=b.merge(reset.assign(reset=True),on=KEY,how="left",validate="one_to_one")
 b=b[b.reset.isna()].drop(columns="reset")
 add("no_substantial_elapsed_reset",len(b),b.pid.nunique())
 f=positive[positive.time.between(20,240)&positive.sbp.between(30,200)][KEY+["datatime","time","sbp"]]
 f=f.merge(b[KEY+["baseline_timestamp"]],on=KEY,how="inner",validate="many_to_one")
 f=f[f.datatime>f.baseline_timestamp]
 agg=f.groupby(KEY,sort=False).agg(nadir=("sbp","min"),distinct_followups=("time","nunique"),first_followup=("time","min"),last_followup=("time","max")).reset_index()
 s=b.merge(agg,on=KEY,how="inner",validate="one_to_one")
 s=s[s.distinct_followups.ge(3)&s.first_followup.le(75)&s.last_followup.ge(150)].copy()
 add("primary_eligible_sessions",len(s),s.pid.nunique())
 if len(s)<1000:raise ValueError("Insufficient eligible clinical sessions; inspect source timing")
 s=s.merge(d,on=KEY,how="left",validate="one_to_one").merge(demo,on="pid",how="left",validate="many_to_one")
 s["nadir90"]=(s.nadir<90).astype(int)
 s["date"]=pd.to_datetime(s.day,format="%Y-%m-%d",errors="raise")
 s["baseline_dbp"]=s.baseline_dbp.where(s.baseline_dbp.between(20,130))
 s["age"]=(s.date.dt.year-pd.to_numeric(s.birthday,errors="coerce")).where(lambda z:z.between(18,100))
 s["male"]=s.gender.map({"M":1.,"F":0.});s["diabetes"]=s.DM.where(s.DM.isin([0,1]))
 excess=100*(s.weightstart-s.dryweight)/s.dryweight
 s["weight_excess_pct"]=excess.where(s.weightstart.between(20,250)&s.dryweight.between(20,250)&excess.between(-10,30))
 save(flow,out,"clinical_cohort_flow.csv")
 save([{"feature":c,"missing_sessions":int(s[c].isna().sum()),"available_sessions":int(s[c].notna().sum())} for c in MORE],out,"feature_availability.csv")
 save([{"sessions":len(s),"patients":s.pid.nunique(),"events":int(s.nadir90.sum()),"event_rate":s.nadir90.mean(),
        "first_followup_median_min":s.first_followup.median(),"last_followup_median_min":s.last_followup.median(),
        "distinct_followups_median":s.distinct_followups.median()}],out,"clinical_prevalence.csv")
 return s

def model():
 return make_pipeline(SimpleImputer(strategy="median",add_indicator=True),StandardScaler(),LogisticRegression(C=1.,max_iter=2000,random_state=SEED))
def metrics(y,p):
 return np.array([roc_auc_score(y,p),average_precision_score(y,p),brier_score_loss(y,p)])
def bootstrap(y,p,groups,n=500):
 ids,inv=np.unique(groups,return_inverse=True)
 order=np.argsort(inv)
 split=np.split(order,np.cumsum(np.bincount(inv))[:-1])
 rng=np.random.default_rng(SEED);rows=[]
 for _ in range(n):
  ix=np.concatenate([split[j] for j in rng.integers(0,len(split),len(split))])
  if len(np.unique(y[ix]))==2:rows.append(metrics(y[ix],p[ix]))
 return np.quantile(np.stack(rows),[.025,.975],axis=0)

def evaluation(d,pred,ref,name,split):
 y=d.nadir90.to_numpy(int)
 point=metrics(y,pred);ci=bootstrap(y,pred,d.pid.to_numpy())
 rows=[{"split":split,"model":name,"metric":m,"value":v,"conditional_CI_low":l,"conditional_CI_high":h,
       "sessions":len(d),"patients":d.pid.nunique(),"events":int(y.sum())} for m,v,l,h in zip(["AUROC","average_precision","Brier"],point,ci[0],ci[1])]
 logit=np.log(np.clip(pred,1e-6,1-1e-6)/(1-np.clip(pred,1e-6,1-1e-6)))
 cal=sm.GLM(y,sm.add_constant(logit),family=sm.families.Binomial()).fit()
 for m,v in [("reference_Brier",brier_score_loss(y,np.full(len(y),ref))),("observed_rate",y.mean()),("mean_predicted",pred.mean()),
             ("calibration_intercept",cal.params[0]),("calibration_slope",cal.params[1])]:
  rows.append({"split":split,"model":name,"metric":m,"value":float(v),"sessions":len(d),"patients":d.pid.nunique(),"events":int(y.sum())})
 return rows

def model_spec(m,features):
 im=m.named_steps["simpleimputer"];sc=m.named_steps["standardscaler"];lr=m.named_steps["logisticregression"]
 names=list(im.get_feature_names_out(features))
 return {"features":features,"transformed_features":names,"imputation_medians":list(map(float,im.statistics_)),
         "missing_indicator_indices":list(map(int,im.indicator_.features_)),"scaler_mean":sc.mean_.tolist(),
         "scaler_scale":sc.scale_.tolist(),"coefficients":lr.coef_[0].tolist(),"intercept":float(lr.intercept_[0]),"C":1.0}

def analyze(s,out,sim_path):
 # Split patients first. Dates and grouping only, no outcome optimization.
 gss=GroupShuffleSplit(n_splits=1,test_size=.25,random_state=SEED)
 dev_idx,hold_idx=next(gss.split(s,groups=s.pid))
 dev=s.iloc[dev_idx].copy();hold=s.iloc[hold_idx].copy()
 cutoff=dev.date.quantile(.75)
 train=dev[dev.date<cutoff].copy();later=hold[hold.date>=cutoff].copy();earlier=hold[hold.date<cutoff].copy()
 assert not set(train.pid)&set(later.pid) and not set(train.pid)&set(earlier.pid)
 assert train.date.max()<later.date.min()
 for d in (train,later,earlier):
  if d.nadir90.nunique()!=2 or d.pid.nunique()<20:raise ValueError("Insufficient held-out endpoint events")
 counts=[]
 for n,d in [("development_early",train),("heldout_later",later),("heldout_earlier",earlier)]:
  counts.append({"split":n,"sessions":len(d),"patients":d.pid.nunique(),"events":int(d.nadir90.sum()),"event_rate":d.nadir90.mean(),
                 "overlap_with_training_patients":0 if n!="development_early" else None})
 save(counts,out,"clinical_split_summary.csv")
 ref=float(train.nadir90.mean());rows=[];preds={};specs={}
 for name,cols in [("start_SBP_only",BASE),("extended_baseline",MORE)]:
  m=model().fit(train[cols],train.nadir90)
  specs[name]=model_spec(m,cols)
  for split,d in [("heldout_later",later),("heldout_earlier",earlier)]:
   pred=m.predict_proba(d[cols])[:,1];rows+=evaluation(d,pred,ref,name,split)
   if split=="heldout_later":preds[name]=pred
 if sim_path:
  sim,_=load(sim_path)
  # Simulation-origin benchmark, not presented as a clinically developed model.
  source=sim.dropna(subset=["nadir90","pre_sbp10"]).copy()
  smodel=make_pipeline(StandardScaler(),LogisticRegression(C=1.,max_iter=2000,random_state=SEED))
  smodel.fit(source[["pre_sbp10"]].to_numpy(),source.nadir90)
  p=smodel.predict_proba((later[["baseline_sbp"]]/10).to_numpy())[:,1]
  rows+=evaluation(later,p,ref,"simulation_to_real_start_SBP","heldout_later")
  preds["simulation_to_real_start_SBP"]=p
 save(rows,out,"clinical_validation_metrics.csv")
 (out/"frozen_real_model_parameters.json").write_text(json.dumps(specs,indent=2),encoding="utf-8")
 y=later.nadir90.to_numpy(int)
 pal={"start_SBP_only":"#087E8B","extended_baseline":"#C65D38","simulation_to_real_start_SBP":"#748598"}
 pretty={"start_SBP_only":"Start SBP only","extended_baseline":"Extended baseline","simulation_to_real_start_SBP":"Simulation to real"}
 fig,axs=plt.subplots(1,2,figsize=(10.5,4.8))
 for n,pred in preds.items():
  fpr,tpr,_=roc_curve(y,pred);auc=roc_auc_score(y,pred)
  axs[0].plot(fpr,tpr,color=pal[n],lw=2,label=f"{pretty[n]} ({auc:.3f})")
  # Fixed equal-width bins, suppress small cells in the aggregate display.
  b=np.minimum((pred*10).astype(int),9)
  vals=[]
  for j in range(10):
   ix=b==j
   if len(np.unique(later.pid.to_numpy()[ix]))>=10 and ix.sum()>=30:
    vals.append((pred[ix].mean(),y[ix].mean()))
  if vals:
   q=np.array(vals);axs[1].plot(q[:,0],q[:,1],"o-",color=pal[n],label=pretty[n])
 axs[0].plot([0,1],[0,1],ls="--",color="#AAB0B7");axs[0].set(xlabel="False positive rate",ylabel="True positive rate",title="Discrimination")
 axs[0].legend(frameon=False,fontsize=8,loc="lower right")
 axs[1].plot([0,1],[0,1],ls="--",color="#AAB0B7");axs[1].set(xlabel="Mean predicted probability",ylabel="Observed event rate",title="Calibration (aggregated bins)",xlim=(0,1),ylim=(0,1))
 axs[1].legend(frameon=False,fontsize=8)
 for ax in axs:ax.spines[["top","right"]].set_visible(False);ax.grid(alpha=.15)
 fig.suptitle("HEMOBP: later sessions from entirely held-out patients");fig.tight_layout();fig.savefig(out/"clinical_heldout_validation.png",dpi=180);plt.close(fig)
 versions={p:metadata.version(p) for p in ["pandas","numpy","matplotlib","statsmodels","scikit-learn","scipy"]}
 (out/"clinical_versions.json").write_text(json.dumps({"versions":versions,"random_seed":SEED,"protocol":"HEMOBP single-center patient-temporal holdout"},indent=2),encoding="utf-8")
 print("HEMOBP_CLINICAL_ANALYSIS_COMPLETE")
 print(pd.DataFrame(counts).to_string(index=False))
 print(pd.DataFrame(rows).query("metric in ['AUROC','Brier','observed_rate','mean_predicted']").to_string(index=False))

def main():
 p=argparse.ArgumentParser();p.add_argument("--data-dir",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--simulated-example",type=Path)
 a=p.parse_args()
 if a.output.exists() and any(a.output.iterdir()):raise ValueError("Choose empty output directory")
 a.output.mkdir(parents=True,exist_ok=True)
 s=cohort(a.data_dir,a.output)
 print("Clinical cohort constructed:",len(s),"sessions,",s.pid.nunique(),"distinct patient codes",flush=True)
 analyze(s,a.output,a.simulated_example)
if __name__=="__main__":
 with threadpool_limits(limits=1):main()
