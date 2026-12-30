# Protocol for independent institutional validation

The real HEMOBP-based models are fixed in [frozen_real_model_parameters.json](../results/hemobp_aggregates/frozen_real_model_parameters.json). The later patient-held-out HEMOBP results provide an internal temporal/new-patient assessment, not external institutional validation. An independent center must supply legitimately authorized, locally de-identified data.

See the [cohort feasibility assessment and collection specification](EXTERNAL_COHORT_FEASIBILITY.md) for screened sources, required approvals and the session-level extraction format.

Prepare a private CSV, one eligible patient-session per row, with these columns:

- `pid`: pseudonymous patient-group key; `session_id`: unique session key within patient. Neither is exported.
- `baseline_sbp`, `baseline_dbp`: initial valid SBP/DBP at reported elapsed 0–15 min, mm Hg. Include only baseline SBP 90–200 mm Hg.
- `nadir90`: 1 if subsequent observed SBP <90, else 0. Apply the same timing and coverage criteria to both labels: valid SBP 30–200, elapsed 20–240 min, at least three distinct follow-up times, first ≤75 min, last ≥150 min, no substantial elapsed reset. Code 0 only with adequate observed coverage and no qualifying SBP. A different clinical or symptom-based endpoint requires a separate analysis.
- `age`: years, `male`: 1 male / 0 female, `diabetes`: 1 documented diabetes / 0 no diabetes, `weight_excess_pct`: 100 × (starting weight − dry weight) / dry weight. Leave unavailable optional fields blank (not zero); training medians and indicators are applied from the frozen model. Ensure predictor values are available at the start of treatment.
- Do not mix previously evaluated development patients into the new external cohort. Retain center and time-window provenance separately; do not send identifiable records to GitHub.

Execute privately with the development event prevalence frozen at 4853 / 57697 = 0.08411182557152018:

```bash
python scripts/validate_external_cohort.py --input /authorized/local/cohort.csv --model-spec results/hemobp_aggregates/frozen_real_model_parameters.json --training-reference-prevalence 0.08411182557152018 --output results/external_validation_aggregate.csv
```

This reconstructs training preprocessing and coefficients, makes no model adjustments, computes session-level AUROC/AP/Brier, conditional patient-bootstrap uncertainty and descriptive calibration. No patient-level prediction is saved. Public dissemination requires the data owner's approval, disclosure review and relevant ethics/permission. A model that fails external calibration should not be described as clinically validated; any subsequent recalibration is a separately specified development step and needs further validation.
