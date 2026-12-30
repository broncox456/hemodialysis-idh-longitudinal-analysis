# Data provenance correction (30 December 2026)

A review of the historical development conversation revealed an explicitly simulated workbook of 55 patients, 415 sessions and 44.8% probable IDH, all exact matches to the workbook previously treated as an unverified clinical export in this repository. The historical conversation also documents modifying clinical variables and a composite-risk-derived hypotension flag to achieve target frequencies. The original unmodified dialysis-machine records have not been established.

The safest and scientifically appropriate interpretation is **simulated/modelled example data**, not independently observed clinical data. The exact stochastic generation code and final transformation history are not available. The historical flag should be described as a generated proxy, not a clinical endpoint. The separate recalculated observed-column SBP nadir is a reproducible mathematical outcome in the simulated workbook, not verified patient physiology.

All previous numerical outputs are computational demonstrations on this example. They do not establish prevalence, associations, prediction performance, patient phenotypes or external clinical validity. A separate public clinical-cohort analysis is required for genuine evidence. The dataset remains private and no individual records are included. This correction supersedes the earlier wording describing the example as a clinical cohort.

Private development records are retained by the project owner; no private conversation, patient-level data or source workbook are redistributed.
