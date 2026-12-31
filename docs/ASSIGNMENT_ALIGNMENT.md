# Assignment evidence map · G6 Extra Trees

Reference: the [provided repository](https://github.com/belattarkhadidja/PM2.5-forecasting-master1-da), especially `data/Template_Github.pdf`, `data/Updated version PM25_Forecasting_Mini projetc (3).pdf` and `data/All files_CSV (2).pdf`. That repository includes G22-specific work; its names, model and outputs are not used as G6 results.

## Required layout

| Template item | Our evidence |
|---|---|
| Root README/dependencies/ignore rules | [README](../README.md), pinned requirements, data/cache exclusions |
| data/raw, data/processed, placeholders | local directories, checksum-verified archive download |
| Three named notebooks | [notebooks](../notebooks/), executed independently |
| Source modules and stage scripts | [source/launcher map](REPRODUCIBILITY.md) |
| Frozen temporal/spatial/standard JSONs | [folds](../folds/README.md), canonical grouped files and root copies |
| Nine standardized CSVs | [result index](../results/README.md), grouped evidence and consolidated copies |
| Generated EDA/correlation/robustness plots | [figures](../figures/README.md) |
| English 10–15-page report | [technical_report.pdf](../reports/technical_report.pdf) |
| PowerPoint/PDF presentation | [slides.pptx](../presentation/slides.pptx), 12 slides |

## Experimental requirements

Evidence paths below are relative to results/G6_ExtraTrees unless stated otherwise.

| Section | Evidence | Scope |
|---|---|---|
| §3 / §5.1 audit/cleaning | audit.json, source_inventory, source_missingness, cleaning_counts, station_mapping | executed |
| §5.1 EDA/relationships | Exploratory_Data, correlations, high_correlations, aod_conditional_associations; notebook 01 | development distributions; optional unavailable diagnostics identified in notes |
| §5.2 temporal exploration | Exploratory_temporal, lead_lag, monthly_drift, annual_drift; notebook 02 | exact calendar/contiguous segments; daily data cannot establish diurnal variation |
| §5.3 preprocessing | feature_manifest, preprocessing_fold_checks, validation_checks; source/tests | training-only medians, explicit gas indicators, causal history |
| §5.4 splits | frozen JSONs, fold_overview, results.csv | five temporal, five station-spatial, five diagnostic random folds |
| §6.1§6.3 reproducibility/metrics | experiments.csv, results.csv, tests/verifier | exact versions/seed/hashes/timings; RMSE/MAE/R²/MAPE; fold SD/CIs |
| §6.4 robustness | learning_curve, hyperparameter_robustness, outlier_sensitivity | calendar fractions, own-reference perturbations, same unfiltered validation for IQR comparison |
| §6.4 future | future_predictions, monthly_future_rmse, error tables | starts 2025; previously viewed period disclosed |
| §6.5 G6 tuning | search_candidates.json, hyperparameters.csv | 12 distinct trials per outer fold, inner chronological holdout, top three |
| §6.7 explanation | feature_importance, ranking_stability, representative_cases; notebook 03 | validation permutation, within-model fold/scheme ranks; observed cases are descriptive |
| §7 statistics | comparisons.csv | paired same-scheme baselines, Holm over six tests, bootstrap deltas/exact signs; five dependent folds limit inference |
| §8 reference ablation | ablation.csv, src/ablation.py | schema only: G6 is outside the seven reference methods |
| §9 deliverables | report, slides, source, notebooks, table copies | G6 evidence completed; oral delivery/Google Sheet external |

## Shared dependencies

Cross-model significance and cross-model explanation stability require other groups' predictions/results on the same population and frozen folds with comparable search budgets. Three configurations and baselines do not replace assigned cross-group models. Independent peer rerunning and the professor's submission-sheet entry are unverified.

The team requested keeping `G6_ExtraTrees`; the assignment's separate BXX-YY identifier has not been supplied or invented.
