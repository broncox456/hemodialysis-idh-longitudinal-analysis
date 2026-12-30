"""Locked external-validation adapter for a separate authorized clinical cohort.

Input is prepared locally using the HEMOBP protocol's eligibility and endpoint rules.
No model training, recalibration, individual output or threshold optimization occurs.
"""
import argparse,json
from pathlib import Path
import numpy as np,pandas as pd
from scipy.special import expit
from threadpoolctl import threadpool_limits
from analyze_hemobp import evaluation
def predict_from_spec(frame,spec):
    cols=spec["features"]; x=frame[cols].to_numpy(float)
    if np.isinf(x).any():raise ValueError("Infinite predictor value")
    missing=np.isnan(x)
    x=np.where(missing,np.asarray(spec["imputation_medians"]),x)
    indices=spec["missing_indicator_indices"]
    if indices:x=np.column_stack([x,missing[:,indices].astype(float)])
    scale=np.asarray(spec["scaler_scale"])
    if x.shape[1]!=len(scale) or not np.all(scale>0):raise ValueError("Invalid frozen model spec")
    z=(x-np.asarray(spec["scaler_mean"]))/scale
    return expit(z@np.asarray(spec["coefficients"])+spec["intercept"])
def main():
    p=argparse.ArgumentParser();p.add_argument("--input",type=Path,required=True);p.add_argument("--model-spec",type=Path,required=True)
    p.add_argument("--training-reference-prevalence",type=float,required=True)
    p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    if a.output.exists():raise FileExistsError("Choose a fresh aggregate output")
    if not 0<a.training_reference_prevalence<1:raise ValueError("Invalid development prevalence")
    d=pd.read_csv(a.input)
    required={"pid","session_id","nadir90","baseline_sbp","baseline_dbp","age","male","diabetes","weight_excess_pct"}
    if not required.issubset(d):raise ValueError("Missing harmonized fields")
    if d[["pid","session_id","nadir90","baseline_sbp"]].isna().any().any() or d.duplicated(["pid","session_id"]).any():raise ValueError("Missing or duplicate keys")
    if not d.nadir90.isin([0,1]).all() or d.nadir90.nunique()!=2 or not d.baseline_sbp.between(90,200).all():raise ValueError("Invalid endpoint or baseline inclusion")
    if d.pid.nunique()<20:raise ValueError("Too few patient clusters for evaluation")
    spec=json.loads(a.model_spec.read_text(encoding="utf-8"))
    rows=[]
    for n,m in spec.items():
        result=predict_from_spec(d,m)
        rows.extend(evaluation(d,result,a.training_reference_prevalence,n,"authorized_external_cohort"))
    a.output.parent.mkdir(parents=True,exist_ok=True);pd.DataFrame(rows).to_csv(a.output,index=False)
    print("EXTERNAL_EVALUATION_AGGREGATES_COMPLETE")
if __name__=="__main__":
    with threadpool_limits(limits=1):main()
