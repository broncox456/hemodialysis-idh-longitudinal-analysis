"""Post-hoc comparator: pre-session systolic blood pressure alone.
Same frozen patient-group splits, endpoint and regularization as the candidate model.
"""
import argparse
from pathlib import Path
import pandas as pd
from threadpoolctl import threadpool_limits
from analyze_idh import load,cv_model

def main():
    p=argparse.ArgumentParser();p.add_argument("--input",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    if a.output.exists():raise FileExistsError("Choose a new aggregate file")
    a.output.parent.mkdir(parents=True,exist_ok=True)
    d,_=load(a.input)
    rows=[]
    for endpoint in ["recorded_idh","nadir90"]:
        m,_=cv_model(d,endpoint,["pre_sbp10"])
        for r in m:r["model"]="pre_sbp_only_posthoc"
        rows+=m
    pd.DataFrame(rows).to_csv(a.output,index=False)
    print("POSTHOC_SBP_BENCHMARK_COMPLETE")
if __name__=="__main__":
    with threadpool_limits(limits=1):main()
