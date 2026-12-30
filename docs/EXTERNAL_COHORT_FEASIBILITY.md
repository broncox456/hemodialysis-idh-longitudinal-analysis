# Independent validation: feasibility and data collection

Status: 30 December 2026. No institution-independent clinical evaluation has been performed. The real HEMOBP model remains unchanged. Candidate sources were screened on their provenance and field availability before examining new model performance.

## Candidate source screening

| Clinical source | Availability | Decision |
| --- | --- | --- |
| HEMOBP, MacKay Memorial Hospital, Taiwan ([dataset](https://doi.org/10.6084/m9.figshare.6260654.v3)) | Public, already used for development and internal holdout | Not independent. |
| Hospital Principe de Asturias, Spain ([dataset](https://doi.org/10.17632/7kmtsmsgfw.1)) | Public processed session files | Inspected session file lacks serial pressures, a verifiable starting SBP and a compatible Nadir90 outcome; excluded. |
| Thumbay University Hospital, United Arab Emirates ([dataset](https://doi.org/10.6084/m9.figshare.24417031.v2); [study](https://doi.org/10.12688/f1000research.144153.2)) | Public CC BY 4.0 workbook; MD5 785ab031b221711cbc629224249d2d8c | Downloaded and inspected three worksheets (47 patient rows per sheet including baseline characteristics, labs and patient-level totals). No session-level initial/serial SBP or elapsed minutes. Despite the catalogue description, the downloadable workbook cannot support the frozen session-level endpoint. Excluded before scoring. |
| Frequent Hemodialysis Network Daily Trial ([NIDDK repository](https://repository.niddk.nih.gov/study/44); [protocol section 6.2.7](https://repository.niddk.nih.gov/media/studies/fhn_daily/Protocol.pdf)) | Controlled-access, multicenter US/Canada cohort; protocol specifies pre/post and nadir BP from run sheets | Promising but unverified fit: confirm that session-level measurements and observation windows can be identified, and restrict to comparable in-center conventional sessions. If only nadir summaries are accessible, analyze as a differently ascertained endpoint, not the exact primary replication. |
| HEMO Study ([NIDDK repository](https://repository.niddk.nih.gov/study/7); [published nadir-based analysis](https://pmc.ncbi.nlm.nih.gov/articles/PMC4341481/)) | Controlled-access multicenter trial | Potentially suitable if approved files include session-linked starting/serial pressures with time coverage; not verified. |
| Korean two-center IDH study ([article](https://doi.org/10.3389/fmed.2022.878858)) | Published Nadir90 outcome, hourly and additional blood pressure readings | No authorized session-level data obtained. Exact timing and coverage must be harmonized before use. |

An aggregate table, a reference article, a synthetic dataset, or a new partition of HEMOBP is not evidence of external institutional model validation. Candidate raw files are not redistributed.

## Preferred path: an authorized Dominican maintenance-hemodialysis cohort

A retrospective consecutive-session export at another dialysis center would be directly relevant to geographic transportability. Obtain institutional approval for secondary use and an ethics determination as applicable before processing. The originating center should retain the re-identification key; the analytic dataset must not contain names, national IDs, MRNs, contact information, addresses or exact calendar timestamps. An independent grouping key per patient and session-relative minutes are sufficient for the primary model. Do not collect additional clinical variables purely for this validation.

Minimum source export (long-format, no real records in this example):

```csv
pid,session_id,elapsed_min,sbp_mmHg,dbp_mmHg
```

Optional baseline fields (one row per session, established at or before treatment start):

```csv
pid,session_id,age_years,male,diabetes,starting_weight_kg,dry_weight_kg
```

Use the first chronologically recorded measurement at elapsed 0-15 minutes; exclude baseline SBP outside 90-200 mm Hg. Exclude ambiguous session links and resets of more than 15 minutes in a positive elapsed sequence. Use only subsequent valid SBP 30-200 mm Hg at elapsed 20-240 minutes, after the baseline measurement; require at least three distinct follow-up times, first at or before 75 minutes, last at or after 150 minutes. Primary label is observed subsequent nadir SBP <90 mm Hg. A session that lacks sufficient coverage is excluded, not recorded as a non-event. Baseline DBP outside 20-130, age outside 18-100, weight outside 20-250 kg, or calculated weight excess outside -10% to 30% is missing. The frozen model's optional-feature imputation is unchanged. Retain source, time range and eligibility counts as aggregate metadata.

- Include consecutive eligible rather than selected hypotensive sessions. Record numbers of unique patients and visits, event rate, missingness and measurement frequency. Verify that no development patient is present.
- Determine sample size from target precision for discrimination and calibration, prevalence and the distribution of the frozen linear predictor, allowing for within-patient dependence. At approximately 8% event prevalence, 2,500 eligible sessions would provide about 200 events on average before accounting for clustering. This is feasibility arithmetic, not a sufficient sample-size calculation. A precise target should be simulated using plausible patient-level cluster sizes and intrapatient correlation; many sessions from a few patients are not an adequate substitute for independent patients. See [Riley et al. 2021](https://doi.org/10.1002/sim.9025) and [Riley et al. 2024](https://doi.org/10.1136/bmj-2023-074821).
- Apply the locked model without fitting coefficients, selecting a new risk threshold or recalibrating. Report AUROC, average precision, Brier score, event frequency and calibration with patient-clustered uncertainty where estimable. Report a negative or imprecise result as such. No clinical application is justified solely by this study.

## Controlled access alternative

The NIDDK [requestor guidance](https://repository.niddk.nih.gov/pages/for_requestors) describes an online application and a legally binding institutional data-use agreement. Confirm the requested variable content and permitted secondary use before submitting an institutional request. The application requires an investigator and an authorized institution official. No request has been submitted or permission presumed. The following is a draft study scope, not a submitted application.

> Independent geographic evaluation of fixed, pre-existing logistic regression models for subsequent observed SBP below 90 mm Hg during conventional maintenance hemodialysis. Request only pseudonymous patient/session grouping, initial SBP/DBP and elapsed intradialytic pressure measurements, with optional baseline age, sex, diabetes and starting/dry weight. Evaluate discrimination, overall accuracy and calibration without refitting or patient-specific reporting. If measurement timing is unavailable, report a separate outcome-ascertainment sensitivity analysis or determine that the source is unsuitable. No individual data will be redistributed.

See [external evaluation instructions](EXTERNAL_VALIDATION.md) and the [frozen parameters](../results/hemobp_aggregates/frozen_real_model_parameters.json).
