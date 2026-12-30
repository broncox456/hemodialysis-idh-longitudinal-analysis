"""Check the release's aggregate evidence and explicit allowlist of tracked files."""
from pathlib import Path
import csv,subprocess
ROOT=Path(__file__).resolve().parents[1]
p=ROOT/"results/clinical_aggregates"
def table(name):
    with (p/name).open(encoding="utf-8-sig",newline="") as f: return list(csv.DictReader(f))
def row(name,**filters):
    xs=[r for r in table(name) if all(r[k]==str(v) for k,v in filters.items())]
    assert len(xs)==1,(name,filters)
    return xs[0]
def integer(r,k):return int(r[k])
def main():
    q=table("data_quality.csv")[0]
    assert integer(q,"raw_sessions")==integer(q,"unique_sessions")==415 and integer(q,"unique_patients")==55
    assert integer(q,"stored_min_sys_differs_from_observed_intradialytic_nadir")==189
    r=row("rates.csv",endpoint="recorded_idh",group="all")
    n=row("rates.csv",endpoint="nadir90",group="all")
    assert integer(r,"events")==186 and integer(n,"events")==39
    assert abs(float(r["session_rate"])-186/415)<1e-12 and abs(float(n["session_rate"])-39/415)<1e-12
    a=table("vascular_access.csv"); assert sum(integer(x,"sessions") for x in a)==415
    assert sum(integer(x,"sessions") for x in a if "catheter" in x["access"])==294
    assert sum(integer(x,"sessions") for x in table("endpoint_agreement.csv"))==415
    for endpoint in ("recorded_idh","nadir90"):
        folds=[r for r in table("grouped_cv_folds.csv") if r["endpoint"]==endpoint]
        assert len(folds)==5 and sum(integer(x,"test_sessions") for x in folds)==415
        assert all(integer(x,"patient_overlap")==0 and integer(x,"test_patients")>=5 for x in folds)
    assert len(table("gee_models.csv"))==21 and all(r["status"]=="converged" for r in table("gee_models.csv"))
    assert integer(table("cluster_stability.csv")[0],"selected_k")==2
    assert all(integer(r,"patients")>=5 for r in table("cluster_aggregate_profiles.csv"))
    assert all(integer(r,"patients")>=5 for r in table("rates.csv"))
    assert float(row("grouped_cv_metrics.csv",endpoint="nadir90",metric="AUROC")["value"])>.85
    assert float(row("posthoc_pre_sbp_benchmark.csv",endpoint="nadir90",metric="AUROC")["value"])>float(row("grouped_cv_metrics.csv",endpoint="nadir90",metric="AUROC")["value"])
    expected={"README.md","CITATION.cff","requirements.txt",".gitignore",
              "docs/ANALYSIS_PLAN.md","docs/RESULTS.md","docs/DATA_DICTIONARY.md",
              "scripts/analyze_idh.py","scripts/generate_synthetic.py","scripts/benchmark_sbp.py","scripts/within_between.py","scripts/validate_release.py","tests/test_pipeline.py"}
    allowed_evidence={"data_quality.csv","rates.csv","endpoint_agreement.csv","vascular_access.csv","gee_models.csv","historical_score_categories.csv","historical_score_summary.csv","grouped_cv_metrics.csv","grouped_cv_folds.csv","cluster_candidates.csv","cluster_aggregate_profiles.csv","cluster_stability.csv","versions.json","endpoint_rates.png","gee_forest.png","held_out_validation.png","cluster_profiles.png","posthoc_pre_sbp_benchmark.csv","within_between_exploratory.csv"}
    expected|={"results/clinical_aggregates/"+n for n in allowed_evidence}
    staged=set(subprocess.check_output(["git","ls-files"],cwd=ROOT,text=True).splitlines())
    assert staged==expected,("Unexpected tracked path(s)",staged-expected,expected-staged)
    prohibited_headers={"id_paciente","patient_id","sample_id","fecha","date","name","nombre","cedula","turno","maquina","sintomas","comorbilidades"}
    for f in p.glob("*.csv"):
        with f.open(encoding="utf-8-sig",newline="") as h:
            r=csv.reader(h);header=next(r);assert not(prohibited_headers & set(map(str.lower,header))),f.name
            # Release tables are small aggregates, never one row per session/patient.
            assert sum(1 for _ in r)<55,f.name
    # New repo deliberately has no imported history before the prespecified plan.
    first=subprocess.check_output(["git","rev-list","--max-parents=0","HEAD"],cwd=ROOT,text=True).strip()
    assert len(first)==40
    print("AGGREGATE_RELEASE_VALIDATED",len(staged),"allowlisted tracked files")
if __name__=="__main__":main()
