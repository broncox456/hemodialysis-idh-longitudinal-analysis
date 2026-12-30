# Intradialytic hypotension: clinical prediction and reproducibility

**Cristian Arias, MD**
Internal Medicine & Nephrology · MSc in Bioinformatics

A patient-clustered, privacy-conscious study of subsequent low systolic blood pressure during maintenance hemodialysis using the publicly available HEMOBP clinical cohort. The project separates measured outcomes, simulated demonstrations, and genuine held-out performance.

## Clinical study: HEMOBP

The clinical source is [Lin et al., Scientific Data (2019)](https://doi.org/10.1038/s41597-019-0319-8), [HEMOBP v3](https://doi.org/10.6084/m9.figshare.6260654.v3), MacKay Memorial Hospital, Taiwan. The public files contain 165,986 session records and 4.37 million machine measurements. Session linkage, measurement timing and valid follow-up criteria yielded **104,032 eligible sessions from 817 patients**. The primary endpoint is observed subsequent systolic BP <90 mm Hg after a valid start-of-treatment measurement ≥90 mm Hg (8,575 events; 8.24%). This is an objective BP threshold, not symptom-adjudicated IDH.

| Dataset partition | Sessions | Patients | Events |
| --- | ---: | ---: | ---: |
| Earlier development sessions | 57,697 | 598 | 4,853 |
| Later sessions, entirely held-out patients | 6,487 | 75 | 409 |
| Earlier sessions, held-out patients | 20,566 | 201 | 1,932 |

The remaining sessions are not used for fitting or evaluation. The two held-out sets are different time windows and may contain some of the same reserved patients. Neither contains a development patient. The primary test is both patient-disjoint and chronologically later than development.

## Locked clinical-model evaluation

Fixed regularized logistic regression, with development-only imputation and scaling, compared starting SBP alone with a six-variable baseline model. No follow-up blood pressure, interventions, actual session duration or achieved ultrafiltration were used as predictors.

| Model, later patient-held-out set | AUROC (95% conditional CI) | Brier score |
| --- | ---: | ---: |
| Clinical starting SBP only | 0.655 (0.586–0.719) | 0.0581 |
| Clinical extended baseline | 0.636 (0.552–0.708) | 0.0619 |
| Simulation-trained SBP model, real-cohort transport test | 0.655 (0.586–0.719) | 0.0672 |
| Development prevalence reference | — | 0.0595 |

![Clinical-model evaluation in later held-out patients](results/hemobp_aggregates/clinical_heldout_validation.png)

The simple **clinically trained** model shows modest discrimination and somewhat better Brier score than the prevalence reference. Added variables did not improve performance in the primary later test, despite better AUROC in the earlier reserved-patient set. The simulation-origin model had the same AUROC because its single-predictor ranking is monotonic, but markedly worse calibrated probabilities. The results do not support a clinical alert tool without further independent-institution validation.

[Methods and detailed results](docs/HEMOBP_RESULTS.md) · [Primary and secondary validation results](results/hemobp_aggregates/clinical_validation_metrics.csv) · [Prespecified protocol](docs/HEMOBP_PROTOCOL.md) · [Frozen real-model parameters](results/hemobp_aggregates/frozen_real_model_parameters.json)

## Historical simulation: a methodology demonstration

The original workbook was identified as a simulated/modelled example: 55 fictional patients, 415 sessions, and a generated probable-IDH flag. Its provenance was corrected on 30 December 2026. It was not an independently observed clinical dataset. The exact stochastic label-generation parameters are unavailable, so the flag cannot be treated as a clinical definition.

The historical example demonstrates access-label harmonization, patient-clustered GEE, grouped cross-validation, descriptive clustering and outcome auditing. A model evaluated internally in the simulation showed AUROC 0.901 for a recalculated SBP nadir, but only 0.655 on the real clinical cohort, with poor calibration. This is a clear illustration of why synthetic model performance cannot establish clinical efficacy.

[Provenance correction](docs/PROVENANCE_CORRECTION.md) · [Simulation methodology and results](docs/RESULTS.md) · [Synthetic-only aggregate outputs](results/historical_simulation_aggregates/)

## Reproduce the analysis

Install the versions listed in [requirements.txt](requirements.txt) in Python. Download the three HEMOBP files from [the official research dataset](https://doi.org/10.6084/m9.figshare.6260654.v3) into a local ignored directory. Expected URLs and MD5 hashes are provided in [source manifest](results/hemobp_aggregates/source_manifest.csv).

```bash
pip install -r requirements.txt
python -m unittest discover -s tests -v
python scripts/analyze_hemobp.py --data-dir data/external_public --output results/local_clinical_hemobp
```

An optional `--simulated-example PATH` adds the simulation-to-real transport test; the clinical workflow does not require the historical workbook. A separate fictional example can be generated locally and analyzed with `scripts/generate_synthetic.py` and `scripts/analyze_idh.py --source-label synthetic`. No patient-level clinical or historical modelled files are included or redistributed. Two independent runs produced identical key clinical tables and frozen model parameters; six tests passed.

## Institutional external validation

The source-cohort holdout protects against patient leakage and uses future dates, but it is still a single institution. No independent second comparable clinical dataset with the required beginning-of-treatment and serial SBP measurements was verified. The alternative open Spanish dataset provides a different label and a single SBP scalar; a second public UAE workbook contains only per-patient aggregate event counts. The [source-screening and feasibility assessment](docs/EXTERNAL_COHORT_FEASIBILITY.md) documents why neither source can establish the target institutional validation. A [locked external-validation protocol and adapter](docs/EXTERNAL_VALIDATION.md) are available for an authorized independent clinical cohort without model retraining.

## Limits and ethics

The Taiwan study's underlying IRB and consent are described in its original paper. This project is secondary analysis, not an original clinical trial or a clinical decision-support system. Session linkage, irregular timing, selection for completed follow-up, exclusion of baseline hypotension, method heterogeneity and moderate discrimination constrain transportability. Patient codes, dates, individual pressures and predictions are processed locally and never published. The code was developed with AI-assisted implementation and documentation; results are generated from and checked against the public source. The prior simulated workbook stays private.

**Clinical references:** [KDIGO dialysis blood pressure and volume management (2020)](https://pmc.ncbi.nlm.nih.gov/articles/PMC7215236/) · [Flythe et al., IDH definitions and mortality (2015)](https://pmc.ncbi.nlm.nih.gov/articles/PMC4341481/) · [TRIPOD+AI](https://www.tripod-statement.org/).
