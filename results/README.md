# Result tables

Root CSVs follow template filenames. Canonical evidence is in [G6_ExtraTrees](G6_ExtraTrees/); [consolidated copies](consolidated/) add a group column. Packaging refreshes all copies.

| Table | Content |
|---|---|
| [Exploratory_Data.csv](Exploratory_Data.csv) | statistical EDA, cleaning/missingness/associations |
| [Exploratory_temporal.csv](Exploratory_temporal.csv) | regularity, ACF/PACF, stationarity and drift |
| [results.csv](results.csv) | fold/global scores, baselines, configurations/sensitivity |
| [hyperparameters.csv](hyperparameters.csv) | selected/top-three settings per fold/scheme |
| [feature_importance.csv](feature_importance.csv) | measured validation permutation importance |
| [comparisons.csv](comparisons.csv) | paired tests, effects, CIs, correction and optimism gaps |
| [experiments.csv](experiments.csv) | training revision/source hash, versions, seed, time/hardware |
| [ablation.csv](ablation.csv) | required header; G6 is outside Section 8 reference list |
| [ranking_stability.csv](ranking_stability.csv) | within-model Spearman/Jaccard across folds/schemes |

Supporting G6 tables include predictions, monthly/station/season/concentration errors, cases, learning curves, perturbations, IQR sensitivity, source checks and manifests. Blank optional fields mean unavailable/not applicable, not zero. Read notes before pooling schemes, variants or aggregation levels.

Refresh: `python -m scripts.run_evaluation`. Verify: `python -m scripts.check_submission`.
