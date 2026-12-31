# G6 Extra Trees · submission status

All four team members and `G6_ExtraTrees` are retained. The team's source audit, EDA, preprocessing, model training/evaluation, statistical testing and explanation study are implemented and executed.

| Milestone | Evidence | Status |
|---|---|---|
| Source audit/cleaning | audit, source inventory, cleaning counts, notebook 01 | Executed |
| Statistical/temporal EDA | both EDA CSVs, notebooks 01/02 | Executed |
| Causal preprocessing/folds | feature manifest, fold/preprocessing checks, tests | Executed |
| Nested training/evaluation | five folds per scheme, 12-trial search, top three | Executed |
| Robustness | learning curves, own-rank perturbations, IQR sensitivity | Executed |
| Future evaluation | 12,101 rank-one predictions, baseline scores | Executed; previously viewed period disclosed |
| Statistical testing | Wilcoxon/Holm/bootstrap/exact sign enumeration | Executed |
| Errors/explainability | error tables, importances, ranks, cases | Executed |
| Final report/slides | technical_report.pdf, slides.pptx | Generated from the study |
| Template notebooks/modules/launchers | three executed notebooks, template entry points | Implemented |
| Reproducibility checks | unit tests, scripts.check_submission, GitHub workflow | Automated |
| Project GitHub repository | https://github.com/amineTass/pm25-forecasting-extra-trees | Published |

## External or inapplicable items

- **BXX-YY code:** not supplied; the team requested keeping `G6_ExtraTrees`.
- **Section 8 reference ablations:** G6 is outside the seven reference methods. Schema-only `ablation.csv`; measured G6 sensitivity is separate.
- **Cross-group comparisons/rank stability:** require other groups' compatible results on identical populations/folds. Another repository alone does not establish a paired experiment.
- **Independent peer reproduction:** unavailable.
- **Professor's Google Sheet entry:** unverified.
- **Oral delivery:** slides prepared; attendance/delivery are outside repository checks.
- **Operational forecasting:** latency/calibration unverified; previous-day observations/products assumed available. The previously viewed future period is not a fresh external test.

These are disclosed dependencies/limitations, not fabricated completed results. See [assignment alignment](docs/ASSIGNMENT_ALIGNMENT.md).

## Verification on 31 December 2026

- 12 protocol tests passed on Python 3.12.15.
- Full real-data rerun completed all 15 outer folds plus future evaluation in 468.8 seconds.
- Three template notebooks executed independently with no error cells.
- Future scores recomputed from 12,101 saved rank-one predictions: RMSE 5.252404, MAE 3.216289, R-squared 0.493901.
- Final report has 14 pages; presentation has 12 slides. All four team names are retained.
- Submission verifier passed all nine CSV schemas, consolidated/template copies, fold hashes, prediction scores, notebook execution and documentation links.
