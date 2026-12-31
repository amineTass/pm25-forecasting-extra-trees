# PM2.5 Forecasting · G6 Extra Trees

**Master 1 Data Science · Data Analysis · Academic year 2026–2027**

Daily PM2.5 forecasting one day ahead with **ExtraTreesRegressor**. Our work includes source auditing, statistical and temporal exploration, causal preprocessing, completed training/evaluation, statistical testing, robustness, error analysis and explanation stability.

## Team members

| Student | Assigned project |
|---|---|
| **Amrane Mohamed** | G6 · Extra Trees |
| **Bensaidane Nazim Adem** | G6 · Extra Trees |
| **Tassadit Mohamed Amine** | G6 · Extra Trees |
| **Benabdi Adem** | G6 · Extra Trees |

The team requested retaining `G6_ExtraTrees`. G6 is the method code; a separate professor-assigned `BXX-YY` code has not been supplied. Individual task ownership is not inferred.

## Where to find our work

| Work | Deliverable |
|---|---|
| Final English technical report | [technical_report.pdf](reports/technical_report.pdf) · 14 pages |
| Oral presentation | [slides.pptx](presentation/slides.pptx) · 12 slides |
| Statistical EDA and preprocessing | [01_eda.ipynb](notebooks/01_eda.ipynb) · executed |
| Temporal exploration and folds | [02_timeseries.ipynb](notebooks/02_timeseries.ipynb) · executed |
| Model evaluation and interpretation | [03_test_models.ipynb](notebooks/03_test_models.ipynb) · executed |
| Nine standardized CSV tables | [Result index](results/README.md) |
| Complete G6 numerical evidence | [results/G6_ExtraTrees](results/G6_ExtraTrees/) |
| Consolidation tables | [results/consolidated](results/consolidated/) · explicit group column |
| Frozen development partitions | [Fold index](folds/README.md) · JSON row IDs and checksums |
| Generated plots | [Figure index](figures/README.md) |
| Requirement-by-requirement evidence | [Assignment alignment](docs/ASSIGNMENT_ALIGNMENT.md) |
| Completion and external dependencies | [Submission status](SUBMISSION_STATUS.md) |

The layout follows the [provided repository](https://github.com/belattarkhadidja/PM2.5-forecasting-master1-da) and its `data/Template_Github.pdf`. All scores and deliverables here come from our G6 work. The [reproduction guide](docs/REPRODUCIBILITY.md) maps template filenames to the implementation.

## Main results

RMSE is the primary metric, in µg/m³. CV entries are unweighted means across five folds; future evaluation is pooled. Standard deviations and bootstrap intervals are in [results.csv](results/results.csv).

| Evaluation | Extra Trees | Persistence | Training mean |
|---|---:|---:|---:|
| Temporal CV | 7.222 | 8.323 | 8.821 |
| Spatial CV | 7.646 | 9.033 | 9.091 |
| Random CV · diagnostic | 7.780 | 9.580 | 9.172 |
| Future period · 12,101 rows | **5.252** | 5.873 | 7.421 |

Future MAE is **3.216 µg/m³**, R² is **0.494**, and RMSE is **10.6% lower than persistence**. These are observed differences. Five dependent folds and multiple-testing correction limit statistical conclusions; see [comparisons.csv](results/comparisons.csv).

![Model comparison across validation schemes](figures/model_comparison.png)

## Experimental protocol

- **Data:** Kaggle *Air Quality – Mediterranean Basin (2016–2026)*, version 1. Audit ground/GEE/combined tables, validate alignment, remove missing/invalid targets and map physical stations to fixed nearest GEE locations within 0.25 angular degrees.
- **Forecast:** target on day t, atmospheric inputs at t−1, past PM2.5 history and calendar features. Histories never mix stations or cross missing calendar days. Product availability at issue time remains an assumption.
- **Preprocessing:** training-fold medians, three explicit NO2/CO/O3 indicators, no scaler. There are 19 input features and 22 transformed columns. IDs and coordinates are excluded.
- **Evaluation:** 33,282 development rows before 2025; five temporal folds with a one-day calendar gap, five station-spatial folds and five diagnostic shuffled folds. Future rows never enter development folds.
- **Tuning:** seed 42, 12 predefined random-search trials per outer fold, chronological inner holdout, top-three distinct configurations and own-reference leaf perturbations. Final settings come from the last temporal outer-training inner search.
- **Analysis:** 10/25/50/75/100% training-calendar curves, training-only IQR sensitivity, monthly/station/season/concentration errors, paired Wilcoxon with Holm correction, 2,000 bootstrap draws, exact 32 sign assignments, validation permutation importance and Spearman/Jaccard stability.

## Reproduce

Use **Python 3.12**. CPU execution is supported; no GPU is needed.

```bash
git clone https://github.com/amineTass/pm25-forecasting-extra-trees.git
cd pm25-forecasting-extra-trees
python -m venv .venv
```

Activate with `.venv\Scripts\activate` on Windows or `source .venv/bin/activate` on Linux/macOS, then run:

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s scripts/tests -v
python -m scripts.run_final
```

Or run individual stages in order:

```bash
python -m scripts.run_eda
python -m scripts.run_training
python -m scripts.run_evaluation
python -m scripts.check_submission
```

`scripts/run_windows.cmd` and `scripts/run.sh` run the same full workflow and stop on failure. Existing `python -m src.run`, `python -m src.train` and `python -m src.package_results` remain supported. Actual runtime/hardware are in [experiments.csv](results/experiments.csv).

Raw data, processed caches and fitted models are excluded from Git. Preprocessing downloads Kaggle v1 if `data/raw/dataset.zip` is absent and verifies SHA-256 `bd7a65c975cee1a833ff58a094b48a5a0806488b549ef0510210e8d694fa654b`. For offline execution, place that archive at the same path. Attribution is in [dataset_metadata.json](data/raw/dataset_metadata.json).

For notebooks, install `python -m pip install -r notebooks/requirements-notebook.txt`, launch JupyterLab and select this environment's kernel. Complete command-line training first, then restart and run each notebook top to bottom. Notebook 01 can regenerate deterministic preprocessing; notebook 03 inspects the completed full study. Run `python -m scripts.run_evaluation` afterward to refresh final copies.

## Repository structure

```text
data/           local raw/processed data; tracked attribution and placeholders
notebooks/      01_eda, 02_timeseries, 03_test_models and original notebook
src/            preprocessing, features, splits, models, evaluation, explainability
scripts/        stage launchers, full workflow, submission checks and tests
folds/          template filenames and canonical G6_ExtraTrees partitions
results/        template CSVs, complete G6 evidence and consolidated tables
figures/        template figure names and all G6 generated plots
reports/        technical_report.pdf and original PM25_Report.pdf
presentation/   slides.pptx and original PM25_Presentation.pptx
docs/           assignment alignment and reproduction guide
```

Template outputs are generated copies of canonical grouped files, checked for equality. Change source and regenerate instead of editing CSVs manually.

## Scope and limitations

The future period was evaluated in an earlier project version. This run prevents new future-driven tuning but cannot make it historically untouched. Evaluation is rolling daily one-step forecasting: earlier observed test days can supply later history. Spatial CV holds sites out of model fitting but assumes past observations there; it does not establish transfer to unmonitored locations. Some sites share atmospheric grids. Operational latency and calibration remain unverified.

Section 8 assigns reference ablations to seven methods excluding Extra Trees. Our [ablation.csv](results/ablation.csv) has the required header and no invented reference scores; G6 sensitivity is measured separately. Other groups' aligned results, cross-model explanation rankings and independent peer rerunning remain unavailable. The professor's Google Sheet entry is unverified. See [submission status](SUBMISSION_STATUS.md).

## Sources

- Sarah Ameziane, [Air Quality – Mediterranean Basin (2016–2026), v1](https://www.kaggle.com/datasets/sarahameziane/air-quality-mediterranean-basin-20162026). Metadata attributes OpenAQ, Copernicus and NASA; license is “Other (specified in description)”. Preserve attribution and consult original terms.
- Geurts, Ernst and Wehenkel (2006), [Extremely randomized trees](https://doi.org/10.1007/s10994-006-6226-1), Machine Learning 63, 3–42.
- [Scikit-learn 1.8 ExtraTreesRegressor](https://scikit-learn.org/1.8/modules/generated/sklearn.ensemble.ExtraTreesRegressor.html).
- Hyndman and Athanasopoulos, [Forecasting: Principles and Practice, chapter 5](https://otexts.com/fpp3/toolbox.html).
