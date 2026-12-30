"""Exploratory within/between patient decomposition (retrospective association only).
Patient means use all observed sessions and must not be used as future predictions.
"""
import argparse
from pathlib import Path
import pandas as pd
from threadpoolctl import threadpool_limits
from analyze_idh import load,gee

def main():
    p=argparse.ArgumentParser();p.add_argument("--input",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    if a.output.exists():raise FileExistsError("Choose a new aggregate output")
    d,_=load(a.input)
    features=[]
    for c in ["pre_sbp10","planned_uf10"]:
        d[c+"_between"]=d.groupby("id_paciente")[c].transform("mean")
        d[c+"_within"]=d[c]-d[c+"_between"]
        features += [c+"_between",c+"_within"]
    rows=[]
    for outcome in ["recorded_idh","nadir90"]:
        rows.append(gee(d,outcome,features,"within_between_exploratory_"+outcome))
    a.output.parent.mkdir(parents=True,exist_ok=True)
    pd.concat(rows,ignore_index=True).to_csv(a.output,index=False)
    print("WITHIN_BETWEEN_EXPLORATORY_COMPLETE")
if __name__=="__main__":
    with threadpool_limits(limits=1):main()
