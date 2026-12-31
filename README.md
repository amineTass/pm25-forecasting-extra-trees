# PM2.5 forecasting — G6 Extra Trees

Master 1 Data Science · Data Analysis · Academic year 2026–2027.

**Students:** Amrane Mohamed; Bensaidane Nazim Adem; Tassadit Mohamed Amine; Benabdi Adem.

The assigned method is ExtraTreesRegressor (G6). This project forecasts daily PM2.5 one day ahead using past ground observations, preceding-day atmospheric features and calendar information. It includes development EDA, five-fold temporal/spatial/diagnostic random evaluation, inner hyperparameter search, robustness, statistical baseline comparisons and permutation-importance stability.

## Deliverables

- `reports/PM25_Report.pdf`: 14-page English technical report.
- `presentation/PM25_Presentation.pptx`: 12 slides for a 15-minute presentation plus questions.
- `notebooks/01_EDA_and_Preprocessing.ipynb`: executed exploration, preprocessing and result inspection.
- `results/G6_ExtraTrees/`: standardized CSVs and supporting numerical outputs.
- `results/consolidated/`: identical standardized CSVs with an explicit group column.
- `folds/G6_ExtraTrees/`: frozen row IDs, overview and data/fold checksums.
- `figures/G6_ExtraTrees/`: script-generated figures.

## Reproduce

Use Python **3.12**. No GPU is needed. From the project root:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s scripts/tests -v
.\.venv\Scripts\python.exe -m src.run
.\.venv\Scripts\python.exe -m src.train
.\.venv\Scripts\python.exe -m src.package_results
```

On Linux/macOS replace the executable with `.venv/bin/python`, using `python3.12 -m venv .venv`. The launchers in `scripts/` execute the same full sequence and stop on failure. Training runtime varies by machine; the actual run duration, hardware, versions, seed and training-source hash are in `experiments.csv`. Its `git_commit` identifies that training checkout; `report_source_hash` separately records the report-generation code so layout corrections do not imply a new model fit.

For the notebook, install `notebooks/requirements-notebook.txt` into the same environment, launch JupyterLab and select that environment's kernel. Restart the kernel and run all cells after the command-line study has completed. Its preprocessing cells regenerate EDA and deterministic folds; its training-result cells read the completed study. Run `python -m src.package_results` afterward to refresh the consolidated copies and report. No manual result editing is required.

The source is Kaggle dataset **version 1**, archived in `data/raw/dataset.zip`; if absent, preprocessing downloads and verifies it. The audited SHA-256 is `bd7a65c975cee1a833ff58a094b48a5a0806488b549ef0510210e8d694fa654b`. Source metadata and attribution are in `data/raw/dataset_metadata.json`. Processed data and the fitted model are recreated by the commands above.

## Experimental choices

Seed 42 controls models, candidate sampling, random folds, bootstrap and permutations. The 12-trial random search draws distinct configurations from all five instructor-defined G6 parameter ranges; it is not exhaustive. Tuning uses only an inner chronological holdout within each outer training set. Three distinct top configurations are retained; leaf-size perturbations use each rank's own unperturbed reference. The final settings come from the last temporal outer-training inner search and are fitted on all development rows. Future labels are opened only after development evaluation.

A site is sensor label plus coordinates. Each site maps to a fixed nearest GEE location within 0.25 angular degrees. Forecast rows at t use atmospheric data from t−1. Ground lags and rolling statistics require complete intervening calendar histories. Training-only medians and explicit NO2/CO/O3 missingness indicators prevent imputation leakage; Extra Trees needs no scaler. Entirely absent training columns retain a zero fallback. IDs and coordinates are excluded from model inputs.

The primary model preserves valid extremes. A training-only IQR sensitivity fit evaluates the required outlier-treatment comparison on the same unfiltered temporal validation rows. Learning curves use the earliest fractions of each training calendar; row counts are recorded separately. Permutation importance uses three validation repeats. Statistical comparisons pair the same folds within a scheme, with Holm correction over the six baseline comparisons. Exact sign-permutation tests enumerate all 32 assignments for five pairs.

## Scope and unresolved shared requirements

G6_ExtraTrees is retained at the team's request; G6 is a method code, and the professor's separate BXX-YY code was not supplied. If provided later, set `submission_group_code` in `src/config/project.json` before rerunning the full sequence.

Extra Trees is not among the seven Section 8 ablation reference models. `ablation.csv` contains the required header and no invented scores. Other groups' fold results, reference ablations, cross-model rankings and an independent peer rerun are unavailable. Baseline comparisons and the three Extra Trees configurations do not replace cross-group evidence. GitHub publication and the professor's Google Sheet entry remain pending.

The original project had already evaluated the future period. This rerun avoids new future-driven tuning but cannot make that period historically untouched. Spatial validation assumes that past target observations at a held-out station are available; it does not demonstrate transfer to an unmonitored location. Atmospheric publication latency and sensor calibration are unverified. Optional CSV diagnostics left empty are identified in their notes; blank values are not zero results.

## Git reproduction

The ready-to-send ZIP includes the source dataset and a portable Git repository in `scripts/repository.bundle`. Extract the whole ZIP before opening files. The report, slides and executed notebook can be viewed immediately; rerunning the code requires Python 3.12 and the listed dependencies.

For a separate Git checkout with full version history:

```bash
git clone scripts/repository.bundle pm25-reproduction
cd pm25-reproduction
```

Then run the reproduction sequence. Virtual environments and processed caches are excluded from Git. To submit online, push this repository to your individual GitHub repository and enter its URL in the professor's sheet, following the original supplementary instructions.

## Sources

- Sarah Ameziane, [Air Quality – Mediterranean Basin (2016–2026), v1](https://www.kaggle.com/datasets/sarahameziane/air-quality-mediterranean-basin-20162026). Metadata attributes OpenAQ, Copernicus and NASA and labels the license “Other (specified in description)”; preserve the source attribution and consult the original terms.
- Geurts, Ernst and Wehenkel (2006), [Extremely randomized trees](https://doi.org/10.1007/s10994-006-6226-1), Machine Learning 63, 3–42.
- [Scikit-learn 1.8 ExtraTreesRegressor](https://scikit-learn.org/1.8/modules/generated/sklearn.ensemble.ExtraTreesRegressor.html).
- Hyndman and Athanasopoulos, [Forecasting: Principles and Practice, chapter 5](https://otexts.com/fpp3/toolbox.html).
