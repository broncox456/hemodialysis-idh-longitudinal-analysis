> **Data provenance correction (30 December 2026):** The historical workbook matches an explicitly simulated and modelled example created for methodological development (55 patients, 415 sessions, 44.8% generated flag). The original unmodified clinical records are not established. Accordingly, the results below are **simulation-based demonstrations, not clinical research findings**. See [provenance and correction](docs/PROVENANCE_CORRECTION.md). An independent analysis using public clinical sources is being developed separately.

# Intradialytic hypotension: longitudinal hemodialysis analysis

**Cristian Arias, MD**
Internal Medicine & Nephrology · MSc in Bioinformatics

A methodological analysis of simulated repeated hemodialysis sessions, revisited to distinguish the recorded hypotension indicator from an objectively measured low intradialytic systolic blood pressure (SBP). The focus is on outcome definition, patient-level dependence, and clinically interpretable validation rather than a complex predictive algorithm.

## Clinical question and cohort

The source workbook contains 415 modelled dialysis sessions representing 55 simulated patients. The original complete-case analysis included 394 sessions from 52 patients; 21 sessions with missing interdialytic weight gain (IDWG) had valid outcome observations and are retained for the revised denominator.

| Measure | Sessions | Events | Rate (patient-cluster bootstrap 95% CI) |
| --- | ---: | ---: | ---: |
| Source-recorded probable IDH | 415 | 186 | 44.8% (40.2–49.5%) |
| Observed intradialytic SBP nadir <90 mmHg | 415 | 39 | 9.4% (7.0–11.8%) |
| Historical complete-case source flag | 394 | 170 | 43.1% (38.8–47.4%) |

![Recorded probable flag and observed low systolic BP](results/clinical_aggregates/endpoint_rates.png)

The source binary flag has no documented operational formula in the workbook. The observed nadir is recalculated from scheduled intradialytic measurements, and is not assumed to be identical to symptomatic or intervention-defined hypotension. Only 15 sessions met both endpoints. The recalculated nadir also differed from the stored minimum-SBP field in 189 sessions. These findings limit interpretation of the original label and are reported rather than reconciled by changing the outcome definition retrospectively.

## Methods

- Validate unique patient/session keys, binary outcomes and numerical inputs; distinguish unknown access from fistula. Normalize catheter subtypes and retain missing IDWG explicitly.
- Estimate rates by resampling whole patients. Fit population-averaged logistic generalized estimating equations (GEE) with exchangeable within-patient correlation and bias-reduced covariance.
- Exclude outcome-dependent variables (nadir, saline rescue, intradialytic blood pressure drop, realized session duration) from candidate pretreatment prediction. Recorded UFR incorporates programmed UF and realized session duration, so it is descriptive; programmed UF per dry body weight is the recorded prescription exposure used in the models.
- Evaluate a fixed regularized logistic model using five patient-held-out folds. All preprocessing occurs within training folds. Evaluate calibration and Brier score, not only AUROC. Benchmark against fold-trained prevalence and, in a labeled post-hoc comparison, pre-session SBP alone.
- Treat standardized clustering as an exploratory description of patient averages, not prospective risk phenotyping. Assess separation and bootstrap stability.

## Findings

### Associations depend on the outcome definition

In the GEE model for the recorded probable-IDH flag, none of the prespecified factors showed a statistically clear association. For example, catheter access versus fistula had an adjusted OR of 0.94 (95% CI 0.52–1.68). This is uncertainty, not evidence that catheter use or dialysis prescriptions have no effect.

The reduced model for observed SBP nadir <90 had an adjusted OR of 0.22 (95% CI 0.16–0.32) per 10 mm Hg higher pre-session systolic BP. Because the endpoint is an absolute pressure threshold, this association is physiologically expected. The models cannot establish the relative causal contribution of patient-level versus dialysis-session factors.

![Patient-clustered estimates for the recorded flag](results/clinical_aggregates/gee_forest.png)

### Within- and between-patient association

An exploratory decomposition separated each patient's mean pre-session SBP and programmed UF per dry kg from session-specific deviations around those means. For the observed SBP nadir <90 endpoint, both within-patient pre-session SBP (OR 0.23 per 10 mm Hg, 95% CI 0.16–0.32) and between-patient mean SBP (OR 0.23, 95% CI 0.10–0.51) were associated with lower odds of the observed threshold. For the recorded flag, neither component showed a statistically clear association. This argues against asserting that instability is predominantly patient-level or session-level. The exploratory UF estimates had particularly wide within-patient intervals. Patient means use all observed sessions and are not prospective predictors. The analysis was added after the primary models, not used to select them.

### Internal model validation

| Outcome | Model AUROC (conditional 95% CI) | Model Brier | Prevalence Brier | Post-hoc pre-SBP only AUROC |
| --- | ---: | ---: | ---: | ---: |
| Recorded probable IDH | 0.458 (0.405–0.515) | 0.258 | 0.249 | 0.446 |
| Observed nadir <90 | 0.885 (0.838–0.928) | 0.064 | 0.086 | 0.901 |

![Patient-held-out validation](results/clinical_aggregates/held_out_validation.png)

All 55 patients are held out once across five folds. The source flag model is worse than the prevalence reference by Brier score. The model for observed low SBP has good internal discrimination, but pre-session SBP alone performed at least as well in the same split scheme (AUROC 0.901, Brier 0.063). Thus no incremental value from the multivariable model is demonstrated. Confidence intervals resample patients' held-out predictions, conditional on the fitted models. External validation was not performed.

The historical point score, after correcting catheter classification and requiring complete predictors, has a descriptive AUROC of 0.535 for the recorded flag. It is not recommended for clinical use.

### Exploratory patient-level grouping

Standardizing five retrospective features and comparing k = 2–4 favored k = 2 (silhouette 0.276; 25 and 30 patients). Bootstrap assignment stability was mixed (median adjusted Rand index 0.79, 2.5th percentile 0.19). The clusters describe this sample's blood-pressure changes, recorded events, and rescue interventions; they do not establish distinct biological phenotypes or independent clinical risk classes.

![Aggregate profiles of exploratory groups](results/clinical_aggregates/cluster_profiles.png)

## Reproducing the workflow

Python 3 with the package versions in [requirements.txt](requirements.txt). The real workbook and original repository history are private; neither individual rows nor identifiable or pseudonymized clinical files are distributed. The synthetic generator creates fictional sessions independently of the clinical data for a fully executable demonstration.

```bash
python -m venv .venv
# Activate .venv for your operating system.
pip install -r requirements.txt
python scripts/generate_synthetic.py --output data/synthetic_demo.xlsx
python -m unittest discover -s tests -v
python scripts/analyze_idh.py --input data/synthetic_demo.xlsx --output results/synthetic_demo --source-label synthetic
python scripts/benchmark_sbp.py --input data/synthetic_demo.xlsx --output results/synthetic_demo/posthoc_pre_sbp_benchmark.csv
python scripts/within_between.py --input data/synthetic_demo.xlsx --output results/synthetic_demo/within_between_exploratory.csv
```

The committed [historical simulated-example aggregates](results/clinical_aggregates/) retain a legacy directory name; they are **not clinical estimates**. They are separate from the new, independently generated demonstration outputs. For the actual analysis, an authorized user runs the same entry point with a local workbook path and an untracked output directory using `--source-label local-clinical`. The synthetic data reproduce the workflow, not the clinical estimates.

[Analysis plan](docs/ANALYSIS_PLAN.md) · [Detailed findings and limitations](docs/RESULTS.md) · [Data dictionary and privacy](docs/DATA_DICTIONARY.md)

## Limitations and use

Single-center retrospective sample, short observation period, unverified recorded endpoint operational definition and covariate timestamps, few nadir events, incomplete clinical ascertainment, no independent validation or prospective calibration. The source workbook is a modelled example; its values must not be interpreted as clinical records. The analysis does not establish causality, prescribe a dialysis regimen, or validate a clinical decision tool. Code and aggregate evidence are intended for methodological review. No patient records should be uploaded to the repository.

**References:** [KDIGO dialysis blood pressure and volume management conference report (2020)](https://pmc.ncbi.nlm.nih.gov/articles/PMC7215236/); [Flythe et al., association of mortality risk with IDH definitions (2015)](https://pmc.ncbi.nlm.nih.gov/articles/PMC4341481/); [TRIPOD+AI reporting guidance](https://www.tripod-statement.org/).

The revision used AI-assisted coding and documentation; the numerical results were generated and verified locally.
