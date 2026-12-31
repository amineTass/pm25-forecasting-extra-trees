# Reproduction and template entry points

Run from the project root in Python 3.12 with requirements installed:

```bash
python -m unittest discover -s scripts/tests -v
python -m scripts.run_final
```

## Launchers

| Template launcher | Action | Implementation |
|---|---|---|
| scripts.run_eda | audit, EDA, causal features, frozen folds | src.run |
| scripts.run_training | nested fits, baselines, future scores/importances | src.train |
| scripts.run_evaluation | verify saved scores, consolidate and render report/slides | src.package_results |
| scripts.run_explicability | recompute stability from measured importances; refresh outputs | src.explainability |
| scripts.run_ablation | export schema and explain G6 Section 8 exclusion | src.ablation |
| scripts.check_submission | verify schemas/copies/folds/scores/notebooks/deliverables | submission verifier |

Use `python -m scripts.<name>`. Training performs fitting; evaluation and explicability reuse saved measurements. The full launcher runs EDA → training → packaging → verification, stopping on exceptions.

## Source map

| Requested module | Responsibility |
|---|---|
| src/config.py | paths/settings/seed from settings.py; JSONs remain in src/config/ |
| src/preprocessing.py | training-only medians and gas indicators |
| src/features.py | calendar-safe history constructor/feature list; full joins/calendar encoding in data.py |
| src/splits.py | calendar/station/grid/random partitions and integrity checks |
| src/models.py | assigned factory/search space from model.py |
| src/test_evaluation.py | metrics/tests from evaluation.py; regression tests in scripts/tests |
| src/explainability.py | Spearman/Jaccard stability; permutation importance measured during training |
| src/ablation.py | Section 8 applicability/schema-only reference export |
| src/submission.py | deterministic template copies of canonical G6 artifacts |

## Integrity and provenance

Kaggle v1 is downloaded if missing and checksum-verified. Raw/processed data and model binaries are ignored by Git; placeholders preserve directories. Preprocessing recreates processed data and writes the manifest. Training verifies the development CSV and every listed fold checksum before fitting. Git attributes preserve source/fold/CSV bytes and protect generated PDFs and presentations from line-ending conversion. Supplementary grid folds have no claimed model scores.

Training captures `git_commit`, `git_dirty` and `pipeline_hash` at its start. The dirty flag identifies uncommitted source/artifact changes; the hash identifies Python/JSON code. Packaging preserves training provenance and adds `report_source_hash`. Missing Git remains missing rather than being attributed to a later checkout. Runtime/hardware reflect the actual run. Source hashes include report/presentation modules as well as model code.

## Notebooks

Install `notebooks/requirements-notebook.txt` and select that kernel. Execute each notebook independently:

1. `01_eda.ipynb`: source audit, station mapping, distributions, missingness, associations, preprocessing.
2. `02_timeseries.ipynb`: regularity, ACF/PACF, stationarity, drift, lead–lag diagnostics, causal history, folds.
3. `03_test_models.ipynb`: completed study, parameters, baselines, robustness, errors and explanation stability.

The original integrated notebook is supplementary. Complete command-line training before notebook 03; refresh packaging afterward. Notebooks inspect the full training study rather than silently launching a partial replacement fit.

## Limits

Exact versions/source support reproduction, not a fresh future test, peer validation, calibration or identical cross-group folds. Scores assume rolling daily forecasts and monitored prediction sites.
