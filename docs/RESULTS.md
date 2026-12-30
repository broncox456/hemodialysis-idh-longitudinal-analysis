> **Simulation-only results.** See [provenance correction](PROVENANCE_CORRECTION.md). All numerical findings below describe an artificially modelled workbook, not clinical patients or measured treatment outcomes.

# Corrected analysis: findings and interpretation

## Data integrity

The source file had 415 distinct session keys across 55 patients; 21 missing IDWG measurements occurred in three patients. The original 394-session subset is reproducible: 170 recorded probable-IDH events (43.15%). The full source denominator yields 186/415 (44.82%), rather than treating missing IDWG as absence of outcome. All 415 sessions had the recorded flag and scheduled SBP measurements.

Access labels are preserved as fistula, permanent catheter, and temporary catheter: 121, 171, and 123 sessions respectively, or 294/415 (70.8%) catheter sessions. There were 39 catheter-bearing patients of 55 (70.9%); the historical complete-case catheter fraction was 287/394 (72.8%). The old exact `CATETER` comparison missed both actual catheter labels.

Recorded `probable_IDH` is not a clinically adjudicated outcome; no exact formula is documented. Independent observed intradialytic nadir <90 mm Hg is calculated using all scheduled intradialytic/final SBPs, excluding pre-session values. The two labels are discordant: 15 both, 171 recorded-only, 24 nadir-only, 205 neither. A stored minimum-SBP field differed from the recalculated intradialytic nadir in 189 rows; stored values may represent different definitions, not necessarily errors. The provided rate UFR agrees with programmed UF divided by dry weight and observed duration in all 415 sessions within 0.15 mL/kg/h, so it is not guaranteed to be fixed before intradialytic events.

## Population-averaged association estimates

Recorded flag, all sessions, eight prespecified covariates: GEE converged, bias-reduced robust covariance. All confidence intervals included OR=1. The complete-case IDWG-adjusted sensitivity also produced no clearly supported associations. The working correlation was near zero (-0.016 in the primary model), which does not establish that repeated measures are independent nor that hypotension is predominantly patient-specific.

The reduced nadir model used 39 observed hypotensive events and 55 patients. Pre-session SBP per 10 mm Hg: OR 0.224 (95% CI 0.156–0.322). The programmed UF exposure, age and access estimates had wide intervals including unity. These estimates are observational and not causal. The low-BP threshold naturally relates to baseline BP.

## Within- and between-patient exploratory model
Pre-session SBP was associated with lower odds of observed nadir <90 both within patients (OR 0.229, 95% CI 0.162–0.325) and between patients (OR 0.231, 95% CI 0.105–0.508). The recorded flag did not show clear associations. Within-patient programmed UF estimates were imprecise. This supplementary retrospective decomposition does not establish one source of risk as more important or causal, and patient means cannot be used for prospective prediction.

## Internal validation and comparator

The fivefold patient-held-out models have no patient overlap; normalization occurs inside each training fold. The recorded flag AUROC 0.458 and Brier 0.258 do not support classification. The historical score shows weak retrospective discrimination (AUROC 0.535; low/moderate/high recorded rates 41.0%, 43.9%, 48.8%). Some score inputs are outcome-dependent; do not use it as a prospective risk score.

Observed nadir AUROC 0.885 (conditional patient bootstrap CI 0.838–0.928), Brier 0.0637 vs prevalence 0.0856, AP 0.515 and descriptive calibration slope 0.958. A post-hoc pre-treatment SBP-only model under the same folds achieved AUROC 0.901 and Brier 0.0628; it provides no evidence that added variables improve prediction. The post-hoc comparator was prompted by the initial results and is not an additional external replication. No cutoff was optimized. With 39 events, different settings and covariate timestamps unverified, performance needs prospective/external assessment.

## Clustering

The standardized patient-level analysis selected k=2 by prespecified silhouette ranking under minimum cluster size 5; silhouettes for k=2,3,4 were 0.276, 0.201 and 0.205. The aggregate 25- and 30-patient groups had mean recorded-flag rates 42.3% and 47.1%; rescue saline rates 48.3% and 23.8%. The first group's mean systolic drop was larger (23.0 vs 16.3 mm Hg), despite lower observed UFR. These groups are defined partly by responses and outcomes, so they cannot demonstrate prospective patient-specific susceptibility; bootstrap ARI variability indicates uncertain structural stability.

## Reproducibility and confidentiality

The original repository was made private to protect the clinical workbook, processed rows and individual-level derived tables. No clinical files or original Git history are included in this fresh repository. Only aggregate figures and tables reviewed for disclosure are retained. The generator produces independently invented sessions, not synthetic replicas trained from the source. The clinical workbook and exact dates stay local. The data owner is responsible for ensuring permission to use and release aggregate analyses; consent, ethics review and source-device provenance are not verified here.

The real analysis was rerun against the same local workbook, and the main aggregate CSV outputs matched by SHA-256. Four automated unit tests passed, including access normalization, unknown labels, distinct patient-vs-session rates and patient-disjoint folds. A synthetic end-to-end run succeeded. The post-hoc comparator is separate from the prespecified model.
