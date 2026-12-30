# Data dictionary and privacy design

The local workbook is read from sheet 1. The minimum required input schema is documented in `scripts/analyze_idh.py`; the original clinical dataset is not included. The generated synthetic workbook uses fictional patient IDs beginning SYN and an arbitrary historical date range, with no records copied from the clinical workbook.

| Variable | Meaning | Treatment |
|---|---|---|
| id_paciente, fecha | Local patient/session key | Duplicate check and grouping in memory only; never exported |
| probable_idh | Original source binary outcome | Strict 0/1, missing remains missing; operational definition unverified |
| TA_sistolica_{30min,60min,90min,120min,final} | Observed intradialytic SBP, mm Hg | Recalculate nadir; separate outcome <90 |
| TA_sistolica_pre, TA_diastolica_pre, TA_diastolica_90min | Recorded pressures | Pre-session SBP model; MAP change for description only |
| acceso_vascular | Vascular access | Canonical fistula, permanent catheter, temporary catheter; unknown left missing in binary exposure |
| edad, sexo | Recorded age and sex | Age per decade, binary source coding |
| HB_gdl, FEVI_reducida, infeccion_3m | Recorded laboratory/history fields | Baseline-like variables; ascertainment dates not verified |
| UF_programada_ml, peso_seco_kg | Programmed UF and recorded dry weight | Programmed volume per dry kg (10 mL/kg increment) |
| UFR_ml_kg_h, duracion_sesion_min | Supplied UFR and realized duration | Descriptive only, may be outcome-dependent |
| IDWG_kg | Interdialytic weight gain | Complete-case sensitivity, missing not zero |
| bolo_salino | Recorded rescue saline | Retrospective description only |
| min_sys, drop_sys_max | Stored BP-derived fields | Data quality comparison; independent observed nadir calculation |

Actual clinical code execution accepts a local path (not a repo-relative raw workbook). It outputs aggregate rates, model summaries, validation summaries and cluster profiles; no individual rows, identifiers, dates, model predictions, residuals or patient-level scatter plots are exported. Public aggregate results still require disclosure review: minimum patient group size 5, no individual data or dates, rare groups omitted, no source workbook or provenance hashes. Synthetic workbooks and analysis-run folders are gitignored. This is not a clinical decision support system.
