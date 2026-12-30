# HEMOBP: clinical development and patient-temporal holdout

**Clinical data source:** Lin et al., [Dataset supporting blood pressure prediction for the management of chronic hemodialysis](https://doi.org/10.1038/s41597-019-0319-8), *Scientific Data* 6, 313 (2019); [HEMOBP v3](https://doi.org/10.6084/m9.figshare.6260654.v3), MacKay Memorial Hospital, Taiwan. The source article documents de-identified outpatient dialysis records. This analysis uses the public clinical source; the historical modelled workbook is not a clinical cohort.

## Study question and eligibility

Can a model based on blood pressure measured at the beginning of dialysis estimate a subsequent observed systolic blood pressure nadir <90 mm Hg? The endpoint is physiological, not symptomatic or intervention-adjudicated IDH. The [protocol](HEMOBP_PROTOCOL.md) was committed before fitting or observing final endpoint performance.

The machine file has 4,366,298 measurements, and the session file 165,986 records. After excluding missing or ambiguous patient-day keys, linking by pseudonymous patient and calendar day, 110,782 matched sessions were identified. Timing inspection showed a systematic offset between clinic start timestamps and machine date-time, so the documented machine-reported elapsed minutes defined time windows; measurement timestamps were only used to establish ordering. First valid SBP at elapsed 0–15 min and ≥90 mm Hg was required; follow-up SBP 30–200 at elapsed 20–240 min, excluding significant positive elapsed-time resets, required at least three distinct measurements, first ≤75 min and last ≥150 min. These rules were applied symmetrically to both outcome groups.

| Selection step | Sessions |
| --- | ---: |
| Source dialysis records | 165,986 |
| Unique dialysis patient-days | 165,840 |
| Matched machine and session patient-days | 110,782 |
| Eligible initial time and SBP | 107,078 |
| No substantial elapsed-time reset | 106,702 |
| **Primary eligible sessions** | **104,032** |

The final cohort includes 817 distinct pseudonymous patients, 8,575 outcome events (8.24%). The typical session has eight distinct follow-up measurements (median first elapsed 60 min; median last 232 min). Selection excludes unlinked or inadequately monitored sessions and sessions beginning with SBP <90; the resulting proportion is not an unselected national incidence estimate. Shortened treatments may be underrepresented.

## Locked patient and temporal split

Patients were randomly partitioned without outcomes (seed 123; 75% development / 25% reserved). Dates in the development group determined the label-blind 75th-percentile cutoff. Both fixed L2 logistic models were trained strictly on earlier development sessions. No reserved patient appeared in development; the primary test uses only later sessions from reserved patients. This is a rigorous **same-center patient-and-temporal held-out assessment**, not independent institutional external validation. No tuning, threshold selection or recalibration used the held-out data.

| Set | Sessions | Patients | Events (%) |
| --- | ---: | ---: | ---: |
| Development, earlier | 57,697 | 598 | 4,853 (8.41%) |
| Primary: reserved patients, later | 6,487 | 75 | 409 (6.30%) |
| Secondary: reserved patients, earlier | 20,566 | 201 | 1,932 (9.39%) |

The two test sets can share reserved patients with each other, not with training; they are separate time windows, not independent validation cohorts. The remaining sessions are intentionally not used.

## Results

The simple model used starting SBP alone. The extended model used starting SBP, DBP, age, sex, diabetes and starting weight relative to recorded dry weight. Optional missing values were imputed using development-set statistics only. No later BP, actual duration, realized ultrafiltration, or clinical response was a predictor.

| Model, later test | AUROC (conditional 95% CI) | Average precision | Brier score | Mean risk |
| --- | ---: | ---: | ---: | ---: |
| Clinical starting SBP only | 0.655 (0.586–0.719) | 0.130 | 0.0581 | 7.80% |
| Clinical extended baseline | 0.636 (0.552–0.708) | 0.099 | 0.0619 | 8.00% |
| Simulated-workbook SBP model, tested in real data | 0.655 (0.586–0.719) | 0.130 | 0.0672 | 5.60% |
| Development prevalence reference | — | — | 0.0595 | 8.41% |

The observed later test event rate is 6.30%. The clinical SBP-only model offers modest discrimination and slightly improves Brier score over the prevalence reference. The extended baseline did not improve the primary test, although its AUROC was 0.699 in the earlier reserved-patient set, versus 0.639 for SBP alone. Performance depends on time and population mix. No model meets a demonstrated clinical deployment standard.

![Discrimination and calibration in later sessions of held-out patients](../results/hemobp_aggregates/clinical_heldout_validation.png)

The simulated and clinical SBP-only models have identical AUROC on the same cohort because both predictions are monotone transformations of the same predictor. This equality is not evidence of equivalent probabilities: the simulation-trained score has a calibration slope of 0.190 and worse Brier score than the reference. The historical simulated internal AUROC of 0.901 fell to 0.655 in this real-cohort transport test. This is direct evidence of the risk of using generated data to estimate clinical model performance. The clinical SBP-only calibration slope was 1.699 and the extended model slope was 0.495; neither model is ready for clinical use. Intervals resample whole held-out patients conditional on fixed fitted models, not a full refit of the development cohort.

## What external validation has and has not been achieved

A model trained on a modelled/simulated workbook was frozen and evaluated on a separate real clinical dataset: an explicitly labeled simulation-to-real transport test. A new clinical model was developed on HEMOBP and evaluated on later unseen patients at the same institution. These are useful distinct experiments; **neither constitutes independent-institution validation of the new clinically developed model**.

The open Spanish study [Gomez-Pulido et al., Mendeley Data v1](https://doi.org/10.17632/7kmtsmsgfw.1) was inspected. Its published session file exposes a single D_TAS scalar, no serial SBP nadir or identified time-zero measure, and a different fall-based label; it was excluded from external validation for endpoint incompatibility, not model performance.

Additional candidate cohorts and access requirements are recorded in the [external cohort feasibility assessment](EXTERNAL_COHORT_FEASIBILITY.md). No independent qualifying dataset has been scored.

The [locked external evaluator](../scripts/validate_external_cohort.py) reconstructs the real model from [frozen coefficients and preprocessing](../results/hemobp_aggregates/frozen_real_model_parameters.json). An authorized independent institution can harmonize the starting pressure, follow-up SBP endpoint and baseline covariates, then test without retraining. See [external validation input requirements](EXTERNAL_VALIDATION.md). No outside contact, patient data request or clinical intervention was made.

## Reproduction and privacy

Download the first-party public HEMOBP files listed in [source manifest](../results/hemobp_aggregates/source_manifest.csv) to an ignored local data directory; verify their published MD5 hashes. The source license is not specified in the inspected API record, so no raw data are redistributed. Run:

```bash
python scripts/analyze_hemobp.py --data-dir data/external_public --output results/local_clinical_hemobp
```

Optional `--simulated-example PATH` adds the transport test when the authorized historical workbook is available. The primary clinical results require no historic simulated file. Two complete clinical runs matched all seven key source, cohort, split, metric and frozen-parameter files by SHA-256. Six automated tests passed, including exact reconstruction of frozen-model probabilities from exported parameters. All numerical results were generated locally; no pseudonymous ID, date, pressure trajectory, individual prediction or record-level file is shared. The released model coefficients and aggregate summaries are for research-methodology review, not clinical care.

[Clinical cohort flow](../results/hemobp_aggregates/clinical_cohort_flow.csv) · [Split summary](../results/hemobp_aggregates/clinical_split_summary.csv) · [All validation metrics](../results/hemobp_aggregates/clinical_validation_metrics.csv) · [Feature availability](../results/hemobp_aggregates/feature_availability.csv)

Clinical limitations: one institution, differences in time of observation and sampling, missing or ambiguous session links, exclusion of incomplete measurements and starting hypotension, no symptoms or intervention-adjudicated outcome, and moderate performance. The source article describes ethics approval and informed consent for its underlying study; this secondary portfolio analysis neither claims original clinical data collection nor clinical utility.
