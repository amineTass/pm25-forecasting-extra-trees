"""English technical report and presentation, derived from executed result tables."""
import json
from xml.sax.saxutils import escape
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Image, Table, TableStyle
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from .settings import FIGURES, FOLDS, OUTPUT, ROOT


def make_report(data):
    r=data['result'];hp=data['hp'];audit=data['audit'];eda=data['findings'];future=data['future']
    aggregate=data['aggregate'];reference=data['reference'];monthly=data['monthly'];stability=data['stability']
    summary=data['summary'];fs=data['future_scores'];robust=data['robustness'];outlier=data['outlier'];local=data['local']
    comparisons=data['comparisons'];curve=data['curve'];plateau=data['plateau']
    team=json.loads((ROOT/'src/config/team.json').read_text())['members']
    styles=getSampleStyleSheet()
    styles.add(ParagraphStyle(name='Body',fontName='Helvetica',fontSize=10.5,leading=14.7,spaceAfter=9))
    styles.add(ParagraphStyle(name='Cell',fontName='Helvetica',fontSize=8,leading=10.5,spaceAfter=3))
    styles['Heading1'].textColor=colors.HexColor('#164762');styles['Heading1'].fontSize=17
    styles['Heading2'].fontSize=12
    story=[]
    def p(text):story.append(Paragraph(text,styles['Body']))
    def heading(text):story.append(Paragraph(text,styles['Heading2']))
    def page(title):
        if story:story.append(PageBreak())
        story.extend([Paragraph(title,styles['Heading1']),Spacer(1,8)])
    def fig(name,width=465):
        path=FIGURES/name;iw,ih=ImageReader(str(path)).getSize()
        story.extend([Image(str(path),width=width,height=width*ih/iw),Spacer(1,8)])
    def table(headers,rows,widths):
        values=[[Paragraph(escape(str(v)),styles['Cell']) for v in row] for row in [headers]+rows]
        item=Table(values,colWidths=widths,repeatRows=1,hAlign='LEFT')
        item.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e6eef3')),('VALIGN',(0,0),(-1,-1),'TOP'),('LINEBELOW',(0,0),(-1,0),.6,colors.HexColor('#7993a3')),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5)]))
        story.extend([item,Spacer(1,8)])
    def score(scheme,metric='rmse',model='extra_trees'):
        return aggregate[(aggregate.cv_scheme==scheme)&(aggregate.metric==metric)&(aggregate.model_id==model)].iloc[0]
    ts=score('temporal');ss=score('spatial')
    gt=summary.loc['random_diagnostic','extra_trees']-ts.value
    gs=summary.loc['random_diagnostic','extra_trees']-ss.value
    fr=reference[(reference.cv_scheme=='future')&(reference.model_id=='extra_trees')&(reference.metric=='rmse')].iloc[0]
    final=hp[(hp.cv_scheme=='future')&(hp.config_rank==1)].set_index('hyperparameter').value.to_dict()
    recommendation=('Extra Trees has the lower observed future RMSE. Operational use remains conditional on local history, publication latency and monitoring.' if fs['extra_trees']<fs['persistence'] else 'Persistence has the lower observed future RMSE. Its low cost makes it an essential benchmark before adopting Extra Trees.')

    page('PM2.5 Forecasting — G6 Extra Trees')
    p('<b>Master 1 Data Science · Data Analysis · Academic year 2026–2027</b>')
    p('<b>Students:</b> '+escape('; '.join(team))+'.')
    heading('1. Introduction')
    p('PM2.5 is a continuous daily surface concentration, measured in µg/m³. Forecasting it from past air-quality and satellite/reanalysis data is a regression task with a temporal constraint: inputs must be available before the target day. A low error from one random split is insufficient if the model fails on later observations or stations absent from training. This study evaluates the assigned Extra Trees regressor along the three dimensions requested in the project: predictive performance, robustness and explanation stability.')
    p('The Mediterranean Basin dataset provides regional proxy observations for the project’s interest in Algeria. Regional similarity does not establish successful transfer. A model using historical station measurements still requires monitoring at the prediction site. We therefore define the prediction scenario explicitly and qualify the conclusions accordingly.')
    heading('2. Problem statement and research questions')
    p('<b>Main question:</b> Can Extra Trees provide reliable one-day-ahead PM2.5 forecasts under chronological and station-based validation?')
    table(['Question','Evidence'],[
        ['RQ1: Accuracy','Extra Trees versus training mean and persistence; RMSE, MAE, R² and supplementary MAPE.'],
        ['RQ2: Robustness','Five-fold temporal/spatial/random results, training-size curves and top-three parameter perturbations.'],
        ['RQ3: Generalization','Frozen-model evaluation from 2025 onward; monthly errors and station-level error map.'],
        ['RQ4: Explainability','Validation permutation importance, Spearman ranks, top-five overlap and representative errors.']],[115,385])
    p('The report and slides use the same executed CSV files. Extra Trees is the team’s assigned method; the two simple forecasts are baselines. Cross-group conclusions are restricted because other groups’ outputs were not supplied.')

    page('3–4. Related work and assigned ML technique')
    heading('3. Related work')
    p('Geurts, Ernst and Wehenkel [1] introduce extremely randomized trees, randomizing candidate attributes and split thresholds to build a regression or classification ensemble. Their analysis motivates the method’s computational efficiency and bias–variance trade-off. The scikit-learn implementation [2] supplies the regressor used here. These sources explain the algorithm; their experiments do not establish performance on the present regional dataset.')
    p('Forecasting: Principles and Practice [3] discusses benchmark forecasts, point-forecast errors and time-series cross-validation. We apply these ideas with the professor’s explicit split protocol and a persistence benchmark. The dataset publisher [4] describes the OpenAQ, satellite and reanalysis variables. Publisher descriptions establish provenance and intended units; actual row counts, keys and distributions are independently checked against the supplied files.')
    heading('4. Assigned technique: Extra Trees regressor')
    p('A regression tree partitions feature space into regions and predicts the average training target within each leaf. Extra Trees randomizes candidate features and cut points, chooses a split based on squared-error reduction, and averages predictions from many trees. Here bootstrap=False, so each tree uses the available training rows rather than a bootstrap sample. Randomization can reduce the variance of the ensemble relative to an individual tree.')
    p('The model captures nonlinear associations and interactions without requiring scaled inputs or a linear specification. The number of trees affects stability, runtime and storage. Maximum depth and minimum split/leaf sizes constrain complexity; max_features controls feature sampling at each split. We select these settings inside the training data, then refit the chosen pipeline for evaluation.')
    p('The method has no inherent forecasting clock: useful historical information must be represented by valid temporal features. Leaf averages offer limited extrapolation, so rare high concentrations and distribution shifts remain difficult. Correlated lag and rolling predictors may share importance. Feature importance describes predictive dependence, not a physical mechanism or causal intervention.')

    page('5. Architecture and preprocessing')
    table(['Stage','Operation'],[
        ['Audit','Verify source ZIP checksum, dates, columns, coordinate bounds, unique keys and supplied combined values.'],
        ['Clean and match','Remove invalid targets; map each physical site to one fixed GEE location within 0.25 degrees.'],
        ['Construct features','Target at t; atmospheric inputs at t−1; strictly past station history and known calendar.'],
        ['Partition','Development before 2025; frozen five-fold temporal, spatial and diagnostic random indices.'],
        ['Fit and select','Inner chronological holdout within outer training; preprocessing refitted in each training partition.'],
        ['Evaluate','Outer validation scores first; freeze final configuration before future scoring.'],
        ['Consolidate','Generate standardized CSVs, plots, English report and presentation from the same results.']],[100,400])
    p('The physical-site key combines sensor name, latitude and longitude because labels can occur at more than one location. The nearest grid location is fixed for the site; atmospheric data gaps never cause it to switch grids. Distance is Euclidean in angular degrees, not kilometres. Station IDs and coordinates define groups and audit metadata only; they never become predictive inputs.')
    p('Numerical missing values use training-fold medians. NO2, CO and O3 each have an explicit missingness indicator, retained even when a training column is complete. If a column is entirely absent from training, no median exists: the pipeline keeps it with a zero fallback and the gas indicator. Gas values are never forward-filled. Trees use no scaler; no PCA, optional KNN imputer or feature-selection procedure is introduced.')
    p('A target-history lag k requires all intervening calendar observations from 1 through k at the same station. Rolling 3/7-day means and sample standard deviations require complete past windows. Missing days remain missing. No lag crosses a multi-day gap, and no current-day target, backward filling or interpolation from the future enters a prediction.')

    page('6. Dataset and source audit')
    table(['File','Rows','Columns','Date coverage'],[[x['file'],f"{x['rows']:,}",x['columns'],x['date_min']+' to '+x['date_max']] for x in audit['inventory']],[155,55,55,235])
    p(f"The version-1 Kaggle source [4] combines ground observations with GEE features. All {audit['source_checks']['provided_rows']:,} supplied combined rows were traced to the raw target and atmospheric sources with zero mismatches. There are no exact duplicates in the source tables; ground-site/day and grid/day keys are unique. UTC timestamps agree with dates and coordinates fall within geographic bounds. These checks establish internal consistency, not independent sensor calibration.")
    table(['Population / quality check','Count'],[
        ['Missing ground targets',audit['missing_target']],['Ground targets ≤0 removed',audit['invalid_low']],['Ground targets ≥500 removed',audit['invalid_high']],
        ['Valid ground rows',audit['valid_target_rows']],['Physical sites / sensor labels',f"{audit['physical_stations']} / {audit['sensor_names']}"],['Sites inside matching threshold',audit['mapped_stations']],
        ['Valid ground rows at unmapped sites',audit['unmapped_valid_target_rows']],['Same-day development EDA rows',audit['eda_rows']],['Development forecast rows',audit['development_rows']],['Future forecast rows',audit['holdout_rows']]],[365,135])
    mapping=pd.read_csv(OUTPUT/'station_mapping.csv')
    p(f"Ground coordinates span latitude {mapping.latitude.min():.3f} to {mapping.latitude.max():.3f} and longitude {mapping.longitude.min():.3f} to {mapping.longitude.max():.3f} degrees. Repeated site measurements are dependent. The reconstructed same-day join retains all {audit['join_sensitivity']['provided_valid_rows']:,} valid supplied rows and adds {audit['join_sensitivity']['additional_valid_same_day_rows']:,} nearest-coordinate matches. The forecast population differs because it requires atmospheric data on t−1, rather than t.")
    p('License metadata says “Other (specified in description)” and attributes OpenAQ, Copernicus and NASA. It does not establish a blanket redistribution license. A checksum-verified download path preserves source provenance. Shared comparisons must use identical reconstructed populations and frozen indices; otherwise scores from different groups are not directly paired.')

    page('6.1. Numerical exploration and missingness')
    p(f"Development same-day PM2.5 has median {eda['target_median']:.2f}, mean {eda['target_mean']:.2f} and quartiles {eda['target_p25']:.2f} and {eda['target_p75']:.2f} µg/m³. Skewness is {eda['target_skew']:.2f}; a small number of high concentrations can dominate squared error. The proportions above 25 and 50 µg/m³ are {eda['above25_pct']:.2f}% and {eda['above50_pct']:.2f}%. These are assignment reporting thresholds, not an independently adopted health guideline.")
    fig('01_distributions.png',465)
    p('Exploratory_Data.csv reports min/max, quartiles, mean, sample standard deviation, skewness, excess kurtosis and missingness on this same population. IQR and |z|>3 flags identify unusual values, which are retained in the primary study if valid. Sentinel counts refer to the raw ground source. Cleaning records and identifier summaries are explicitly typed so they cannot be mistaken for variable distributions.')
    p('Units are µg/m³ for PM2.5, dimensionless for AOD, mol/m² for NO2/CO/O3, degrees Celsius for temperature, hPa for pressure and m/s for wind. Gas missingness in development EDA is '+', '.join(f"{g}: {eda['gas_missing_pct'][g]:.2f}%" for g in ['NO2','CO','O3'])+'. Missingness by month and station is saved separately because an overall average can hide persistent early-period absence. KNN imputation is not justified by a demonstrated stable training-fold correlation structure. Optional IF, LOF and VIF fields remain empty where not used.')

    page('6.2. Temporal structure and relationships')
    p(f"Within each site’s observed ground-history span, the median missing-day fraction is {eda['median_missing_day_pct']:.2f}%. Median exact-calendar lag-one target correlation is {eda['median_calendar_lag1']:.3f}. The longest contiguous development run is {eda['longest_run_days']} days at {eda['longest_run_station']}; ADF diagnostics were feasible at {eda['sites_tested_adf']} sites. This supports using historical observations while explicitly handling missing calendar days.")
    fig('06_time_diagnostics.png',465)
    p('ACF/PACF describe serial dependence; ADF tests a unit-root null and Ljung–Box tests the absence of serial correlation. ADF/PACF/Ljung–Box use contiguous runs rather than concatenating separated periods. The tests do not prove global stationarity. Data are daily, so lag 24 means 24 days, and a diurnal amplitude is not identifiable. All target temporal summaries use mapped development ground history, while gas-missingness JSON explicitly uses the matched subset.')
    fig('03_temporal_patterns.png',445)
    p(f"The overall Spearman PM2.5–AOD association is {eda['target_correlations']['AOD']:.3f}, with seasonal coefficients "+'; '.join(f"{x['group']}: {x['spearman']:.3f}" for x in eda['aod_seasonal_associations'])+f". Weather-quartile and station summaries inspect confounding. There are {eda['high_correlation_pairs']} predictor pairs with |Pearson or Spearman r| >0.9. Exact-calendar lead–lag correlations are descriptive; future-variable lags never enter the feature manifest. Changes in station mix can affect apparent monthly/yearly drift.")

    page('7. Experimental protocol and search')
    p('The predictor set has 19 inputs: eight atmospheric variables from t−1, derived wind speed, sine/cosine day-of-year, PM2.5 lags 1/2/3/7, and past 3/7-day target means and standard deviations. Three gas indicators bring the transformed dimension to 22. The independent GEE source contains no direct target-derived predictor. All target-history inputs are restricted to days before the target.')
    overview=pd.read_csv(FOLDS/'fold_overview.csv');overview=overview[overview.scheme.eq('temporal')]
    table(['Fold','Train rows','Valid rows','Train end','Validation start'],[[x.fold,x.train_rows,x.validation_rows,x.train_end,x.validation_start] for x in overview.itertuples()],[40,75,75,150,160])
    p('TimeSeriesSplit uses a complete daily calendar with five folds and a one-day gap. Observed gaps can be larger when calendar blocks lack measurements. Spatial GroupKFold holds out station IDs. Shuffled K-Fold (five folds, seed 42) is diagnostic only and never selects the final model. Supplementary grid-grouped fold definitions are saved, but no unexecuted performance claim is made from them.')
    table(['G6 parameter','Instructor-defined candidates'],[['n_estimators','100, 200, 500'],['max_depth','None, 10, 20, 30'],['min_samples_split','2, 5, 10'],['min_samples_leaf','1, 2, 4'],['max_features','sqrt, log2, None']],[160,340])
    p('The declared computational budget is 12 distinct random-search configurations (ParameterSampler, seed 42), below the assignment’s example maximum of 50. The final 20% of each outer training calendar forms an inner holdout with one excluded day before it. Each candidate fits preprocessing only on inner training rows. The best three distinct configurations are retained; the best is refitted on all outer training rows. Outer validation never participates in tuning.')
    p('Final settings are frozen from the last temporal fold’s inner search, then fitted on all development data. The future table is opened after development evaluation. The original project had already inspected that period: this ordering prevents new future-driven tuning but does not restore historical independence.')

    page('8. Quantitative results and metrics')
    p('RMSE = sqrt(mean((y−prediction)²)) is the primary metric. MAE = mean(|y−prediction|) is less sensitive to large errors. R² = 1−SSE/SST can be negative. MAPE = 100×mean(|y−prediction|/y) is computable because invalid nonpositive targets are removed, but small positive observations can still dominate it. MAPE is supplementary and never selects the model. All errors are evaluated on the original PM2.5 scale.')
    rows=[]
    for scheme in ['temporal','spatial','random_diagnostic']:
        for model in ['extra_trees','mean_baseline','persistence']:
            s=score(scheme,model=model)
            rows.append([scheme+' / '+model,f'{s.value:.3f} ± {s["std"]:.3f}',f'{s.ci_lower:.3f}–{s.ci_upper:.3f}',f'{score(scheme,"mae",model).value:.3f}',f'{score(scheme,"r2",model).value:.3f}'])
    table(['Scheme / model','RMSE mean ± SD','95% fold bootstrap CI','MAE','R²'],rows,[155,105,120,60,60])
    p('Each CV estimate is an unweighted mean of five fold scores with sample SD. Percentile confidence intervals use 2,000 bootstrap resamples of folds (seed 42). Training overlap and dependence mean these intervals describe the fold experiment and should not be read as independent population intervals or individual prediction intervals. Coefficients of variation are saved where the mean is nonzero; ratios involving R² require particular care.')
    fig('09_model_rmse.png',440)
    p('The mean baseline uses only the training mean. Persistence uses the exact previous-calendar-day target, falling back to the training mean when unavailable; coverage is recorded in notes. Every baseline is evaluated on the same rows as Extra Trees. This avoids comparing a full-population model with a persistence score restricted to easier contiguous histories.')

    page('8.1. Future evaluation and computational cost')
    rows=[]
    for model in ['extra_trees','mean_baseline','persistence']:
        part=reference[(reference.cv_scheme=='future')&(reference.model_id==model)].set_index('metric').value
        rows.append([model,f'{part.rmse:.3f}',f'{part.mae:.3f}',f'{part.r2:.3f}',f'{part.mape:.2f}'])
    table(['Model','RMSE','MAE','R²','MAPE (%)'],rows,[170,85,85,75,85])
    fig('10_monthly_rmse.png',465)
    p(f"The future evaluation covers {len(future):,} observations, {future.station_id.nunique()} sites and dates {future.date.min().date()} through {future.date.max().date()}. Monthly RMSE varies from {monthly.rmse.min():.3f} to {monthly.rmse.max():.3f} µg/m³. The file includes counts because a monthly error is affected by sample size and station composition. All dates from 2025 onward are included; the available 2026 data do not form a complete year.")
    p('The spatial experiment holds sites out from model fitting but still uses their past target history at issue time. It evaluates a monitored site unseen in training, not an entirely unmonitored location. Different physical sites can share the same atmospheric grid, weakening strict geographic independence. The spatial score therefore cannot justify unconditional regional transfer.')
    elapsed=pd.read_csv(OUTPUT/'experiments.csv').runtime_seconds.iloc[0]
    p(f"The full training study took {elapsed:.1f} seconds. Final rank-one fitting took {fr.fit_time_sec:.3f} seconds; prediction took {fr.inference_time_sec:.3f} seconds for {len(future):,} rows. The compressed model is {fr.model_size_mb:.3f} MB, with {int(fr.n_trees)} trees and {int(fr.n_leaves):,} leaves. Actual hardware, Python/library versions, seed, start/end times and source hash are recorded in experiments.csv. Timings depend on CPU load and are not hardware-independent benchmarks.")
    p('The forecast assumes previous-day atmospheric products and ground observations are available by issue time. Their publication latency has not been verified. Earlier observed days may enter later forecasts within the evaluation period: this is rolling daily one-step forecasting, not a fixed-origin multi-day prediction.')

    page('8.2. Robustness and training-size sensitivity')
    p(f'The optimism gaps are random RMSE − temporal RMSE = {gt:+.3f} and random RMSE − spatial RMSE = {gs:+.3f} µg/m³. A negative gap is consistent with optimistic random validation, but the evaluation populations also differ. The same fold number across schemes is not a valid pairing, so no paired significance test is attached to these gaps.')
    p('Both observed gaps are positive: random validation is not more optimistic in this run.' if gt>0 and gs>0 else 'At least one observed gap is negative; the lower random score should be interpreted with the population differences.')
    fig('13_learning_curve.png',440)
    p('For each temporal outer fold, models use the earliest 10%, 25%, 50%, 75% and 100% of its training calendar and validate on the same next block. All sites on a retained date remain together. Preprocessing is refitted for each subset; hyperparameters remain the fold’s selected settings. Calendar fractions can differ from row fractions, so the actual n_train is retained in results.csv.')
    p((f'The first plateau under the declared rule is {plateau:.0%} of the training calendar: every later incremental mean-RMSE improvement is below 5%.' if plateau is not None else 'No plateau is declared: no evaluated fraction is followed only by incremental mean-RMSE improvements below 5%.')+' A decrease in accuracy with more data is not evidence that a smaller subset is universally preferable; temporal composition changes too.')
    p('Each top-three configuration is perturbed one neighboring step above/below its min_samples_leaf value in {1,2,4}, where possible. A perturbation is compared with that same rank’s unperturbed model. Boundary directions are omitted rather than invented. An absolute relative RMSE change below 5% is called locally stable; this is a descriptive threshold, not a significance test, and outcomes do not revise the selected configuration.')
    table(['Scheme','Perturbations','Median |change| %','Max |change| %'],[[s,len(g),f'{g.relative_change_pct.abs().median():.2f}',f'{g.relative_change_pct.abs().max():.2f}'] for s,g in robust.groupby('cv_scheme')],[160,95,125,120])

    page('9–10. Statistical analysis and ablation scope')
    p('Within each scheme, two-sided paired Wilcoxon tests compare Extra Trees with each baseline on identical folds. Six comparisons form one Holm–Bonferroni family. A negative rank-biserial effect indicates lower Extra Trees errors. Practical relevance means an absolute mean RMSE difference of at least 5% of the development-target mean; this is separate from statistical significance.')
    paired=comparisons[comparisons.comparison_type.eq('paired_wilcoxon')]
    table(['Scheme / baseline','Δ RMSE [95% CI]','Effect','Holm p','Permutation p'],[[x.cv_scheme+' / '+x.model_b,f'{x.delta:+.3f} [{x.delta_ci_lower:+.3f}, {x.delta_ci_upper:+.3f}]',f'{x.effect_size:+.3f}',f'{x.p_value_corrected:.4f}',f'{x.permutation_p:.4f}'] for x in paired.itertuples()],[155,160,55,60,70])
    p('Difference intervals use 2,000 bootstrap draws of paired fold differences. The complementary permutation test enumerates all 2⁵=32 sign assignments exactly, instead of approximating them with 10,000 random draws. With five dependent folds, power is limited. Corrected p>0.05 means insufficient evidence to distinguish the models; it does not establish equivalence. A narrow-looking bootstrap interval cannot remove the dependence or small-sample limitations.')
    p(f'After Holm correction, {int(paired.significant.sum())} of {len(paired)} comparisons meet p<0.05. The practical-size threshold is met by {int(paired.practically_relevant.sum())} comparisons. Thus an observed useful error difference and limited statistical evidence can coexist in this small fold experiment.')
    heading('10. Reference-model ablations')
    p('Section 8 assigns ablations to ElasticNet, SVR-RBF, XGBoost, SARIMAX, LSTM, CNN-LSTM and Stacking. G6 Extra Trees is not a reference model. Those groups’ results were unavailable, so ablation.csv has the prescribed schema and no fabricated result rows. Cross-group model comparisons, shared ablation tables and an independent peer rerun remain unresolved. The following training-treatment comparison addresses Section 5.3.3 within the assigned model; it does not replace the shared reference study.')
    rows=[]
    for metric in ['rmse','mae','r2']:
        a=reference[(reference.cv_scheme=='temporal')&(reference.model_id=='extra_trees')&(reference.metric==metric)].value.mean();b=outlier[outlier.metric.eq(metric)].value.mean()
        rows.append([metric,f'{a:.3f}',f'{b:.3f}',f'{b-a:+.3f}'])
    table(['Temporal metric','Retain valid extremes','Training IQR filter','Difference'],rows,[110,140,140,110])
    p('IQR bounds are estimated only from the outer training target. The sensitivity fit omits training rows outside those bounds and evaluates on the same unfiltered validation rows. Main results preserve plausible extremes. Differences measure the effect of this treatment; they do not justify labeling high pollution measurements as errors.')

    page('11. Error analysis and representative cases')
    fig('11_residuals.png',460)
    levels=data['errors']['level'].set_index('group').reindex(['low (<10)','medium (10-25)','high (25-50)','extreme (>50)']).reset_index()
    table(['Future concentration','n','RMSE','MAE','Bias'],[[x.group,x.n,f'{x.rmse:.3f}',f'{x.mae:.3f}',f'{x.bias:+.3f}'] for x in levels.itertuples()],[180,60,85,85,90])
    p('Bias is prediction minus observation. Negative bias denotes underprediction; large errors at rare high concentrations can dominate RMSE. Seasonal and station tables retain counts, MAE, RMSE and bias. Small site groups should not be treated as precise rankings of geographic difficulty.')
    rows=[]
    for label,part in local.groupby('case',sort=False):
        rows.append([label,str(part.date.iloc[0].date())+' / '+part.station_id.iloc[0],f'{part.pm25.iloc[0]:.2f}']+[f'{part[part.config_rank.eq(k)].prediction.iloc[0]:.2f}' for k in [1,2,3]])
    table(['Case','Date / site','Observed','Rank 1','Rank 2','Rank 3'],rows,[95,145,65,65,65,65])
    p('Cases are near the median target within each required concentration band, plus the rank-one model’s largest absolute future error. All three prediction columns refer to different frozen Extra Trees configurations, not three assigned model families. They share exactly the same case rows. Feature values are saved in representative_cases.csv; these post-evaluation descriptions do not tune the model or claim causal contributions.')
    extreme=local[(local['case']=='largest_error')&(local.config_rank==1)].iloc[0]
    p(f'The largest-error case rises from previous-day PM2.5 {extreme.pm25_lag1:.2f} to {extreme.pm25:.2f} µg/m³, while rank one predicts {extreme.prediction:.2f}. This illustrates a sudden episode missed by the history-dependent predictor. It is a description of the observed case, not proof that a particular atmospheric variable caused the error.')

    page('12. Explainability and ranking stability')
    p('Permutation importance is computed on each outer validation fold with three repeats, seed 42, and increase in RMSE as the score. Permuting a gas input recomputes its deterministic missingness indicator through the pipeline. Thus gas importance covers its value and missingness pattern together; the indicator is not claimed to have an independently measured contribution.')
    fig('12_importance.png',425)
    top=data['importance'][data['importance'].cv_scheme.eq('temporal')].groupby('feature').importance.mean().nlargest(5)
    p('The highest average temporal importances are '+', '.join(f'{escape(k)} ({v:.3f})' for k,v in top.items())+' µg/m³ increase in RMSE. A negative estimate can occur when shuffling improves the measured score. Correlated history inputs can substitute for each other, making individual ranks unstable even when past target information is useful.')
    table(['Comparison','Pairs','Median Spearman ρ','Median top-5 Jaccard','Pass ρ / J'],[[axis,len(g),f'{g.spearman_rho.median():.3f}',f'{g.jaccard_top5.median():.3f}',f'{g.rho_threshold_met.sum()} / {g.jaccard_threshold_met.sum()}'] for axis,g in stability.groupby('comparison_axis')],[120,50,115,125,90])
    p(f'Across-fold comparisons stay within schemes; across-scheme comparisons use average-importance ranks. Spearman covers all 19 inputs; Jaccard is top-five intersection/union. Median across-fold values are rho={stability[stability.comparison_axis.eq("across_folds")].spearman_rho.median():.3f} and Jaccard={stability[stability.comparison_axis.eq("across_folds")].jaccard_top5.median():.3f}, below reference thresholds 0.8 and 0.60. Rankings are therefore not consistently stable. Top-three overlap and comparison identities are saved. Three repeats limit precision; optional SHAP was not added.')
    fig('14_station_errors.png',280)

    page('13–15. Discussion, limitations and conclusion')
    heading('13. Answers to the research questions')
    p(f'<b>RQ1.</b> Temporal RMSE is {ts.value:.3f} ± {ts["std"]:.3f} and spatial RMSE is {ss.value:.3f} ± {ss["std"]:.3f} µg/m³. Future RMSE is {fs["extra_trees"]:.3f}, versus {fs["persistence"]:.3f} for persistence. Accuracy should be read with MAE, rare-event errors and the corrected paired comparisons.')
    p(f'<b>RQ2.</b> The random-versus-temporal and random-versus-spatial gaps are {gt:+.3f} and {gs:+.3f}. Training-size and own-reference leaf perturbations expose sensitivity hidden by one average. They cover the fixed search budget and one local parameter axis, not universal robustness.')
    p(f'<b>RQ3.</b> Future monthly RMSE ranges from {monthly.rmse.min():.3f} to {monthly.rmse.max():.3f}. Spatial holdouts assess stations absent from fitting conditional on available local history. Neither result establishes transfer to an unmonitored Algerian location.')
    p(f'<b>RQ4.</b> Median across-fold Spearman rank agreement is {stability[stability.comparison_axis.eq("across_folds")].spearman_rho.median():.3f}. Importance magnitude and rank stability are complementary. Representative observed cases show prediction errors without providing causal explanations.')
    heading('14. Limitations')
    p('The original project previously inspected the future period; it is not a historically untouched external test. The 12-trial search, one inner holdout, five dependent folds and three permutation repeats limit inference. Calibration, daily aggregation and operational publication latency remain unverified. Missing dates, scarce extremes, station mix and shared grids constrain transfer claims. Other groups’ model/ablation results and a peer rerun were unavailable. G6 is retained as requested; the separate professor-assigned BXX-YY code was not supplied. The project is published at github.com/amineTass/pm25-forecasting-extra-trees. The professor’s Google Sheet entry has not been verified.')
    heading('15. Conclusion')
    p(recommendation+' The final settings are '+escape(', '.join(f'{k}={v}' for k,v in final.items()))+'. A deployment decision should consider measured error, cost, local data availability and explanation stability together.')
    heading('References')
    citations=[
        '[1] Geurts, P., Ernst, D., & Wehenkel, L. (2006). Extremely randomized trees. Machine Learning, 63, 3–42. doi:10.1007/s10994-006-6226-1.',
        '[2] Scikit-learn 1.8.0. ExtraTreesRegressor. https://scikit-learn.org/1.8/modules/generated/sklearn.ensemble.ExtraTreesRegressor.html',
        '[3] Hyndman, R. J., & Athanasopoulos, G. Forecasting: Principles and Practice, 3rd ed. OTexts, Chapter 5. https://otexts.com/fpp3/toolbox.html',
        '[4] Ameziane, S. Air Quality – Mediterranean Basin (2016–2026), Kaggle version 1. https://www.kaggle.com/datasets/sarahameziane/air-quality-mediterranean-basin-20162026']
    for citation in citations:story.append(Paragraph(escape(citation),styles['Cell']))
    report=ROOT/'reports/PM25_Report.pdf';report.parent.mkdir(exist_ok=True)
    def footer(canvas,document):
        canvas.setFont('Helvetica',8);canvas.setFillColor(colors.HexColor('#546875'));canvas.drawString(42,24,'PM2.5 Forecasting | G6 Extra Trees | Master 1 Data Science');canvas.drawRightString(553,24,str(document.page))
    SimpleDocTemplate(str(report),pagesize=(595.28,841.89),leftMargin=42,rightMargin=42,topMargin=34,bottomMargin=40,title='PM2.5 Forecasting — G6 Extra Trees',author='; '.join(team)).build(story,onFirstPage=footer,onLaterPages=footer)
    make_slides(data,team,ts,ss,gt,gs,fr,recommendation)
    print('Generated reports/PM25_Report.pdf and presentation/PM25_Presentation.pptx',flush=True)


def make_slides(data,team,ts,ss,gt,gs,fr,recommendation):
    audit=data['audit'];fs=data['future_scores'];monthly=data['monthly'];plateau=data['plateau']
    slides=[
        ('PM2.5 Forecasting — G6 Extra Trees',team+['Master 1 Data Science · Data Analysis · 2026–2027','One-day-ahead regression: accuracy, robustness, explainability'],None),
        ('Objective and research questions',['RQ1: Error relative to mean and persistence','RQ2: Stability across splits, training sizes and parameters','RQ3: Generalization to dates from 2025 onward','RQ4: Feature rankings and representative errors'],None),
        ('Dataset and audit',[f"{audit['inventory'][0]['rows']:,} ground rows; {audit['physical_stations']} physical sites",f"{audit['invalid_low']+audit['invalid_high']:,} invalid targets removed",f"{audit['development_rows']:,} development and {audit['holdout_rows']:,} future rows",'Fixed station-to-grid mapping; source values verified'],'01_distributions.png'),
        ('Method and causal pipeline',['Extra Trees averages randomized regression trees','19 inputs + three gas missingness indicators','Atmospheric t−1, past ground history, known calendar','Training-fold medians; no scaler; no gap-crossing lags'],None),
        ('Experimental design',['Five temporal folds, one-day calendar gap','Five station groups; shuffled folds diagnostic only','12-trial random search inside each outer training set','Top-three own-reference parameter perturbations','Freeze final settings before future scoring'],None),
        ('Cross-validation results',[f'Temporal RMSE {ts.value:.3f} ± {ts["std"]:.3f}',f'Spatial RMSE {ss.value:.3f} ± {ss["std"]:.3f}',f'Random gaps: {gt:+.3f} temporal; {gs:+.3f} spatial','2,000 fold-bootstrap draws; five-fold uncertainty'],'09_model_rmse.png'),
        ('Robustness and training size',['Chronological 10%, 25%, 50%, 75%, 100% calendars','Same next validation block for every training fraction','Each leaf perturbation uses its own rank’s reference',f'Plateau: {plateau:.0%}' if plateau is not None else 'No plateau meeting the declared rule'],'13_learning_curve.png'),
        ('Future performance and cost',[f"Extra Trees RMSE {fs['extra_trees']:.3f}; persistence {fs['persistence']:.3f}",f'Monthly RMSE {monthly.rmse.min():.3f}–{monthly.rmse.max():.3f}',f'Model {fr.model_size_mb:.2f} MB; inference {fr.inference_time_sec:.3f}s','Site transfer assumes local past measurements'],'10_monthly_rmse.png'),
        ('Statistical evidence and scope',['Paired Wilcoxon; Holm over six baseline comparisons','Mean difference + bootstrap CI + rank-biserial effect','Exact enumeration of all 32 sign assignments','Five dependent folds: low power; no equivalence claim','Shared reference ablations and cross-group results unavailable'],None),
        ('Errors and representative days',['Residuals and season/site/concentration errors','Low, medium, high, extreme and largest-error cases','Same cases for three frozen Extra Trees configurations','Feature values and errors describe associations'],'11_residuals.png'),
        ('Explainability and stability',['Validation permutation importance; three repeats','Full-rank Spearman and top-3/top-5 Jaccard','Reference thresholds: ρ>0.8 and Jaccard>0.60','Correlated features can share importance'],'12_importance.png'),
        ('Conclusion and limitations',[recommendation,'Future period was already examined in the original project','No verified transfer to an unmonitored location','Limited search; latency and peer replication unresolved','Tables and figures derive from one executed study'],None)]
    prs=Presentation();prs.slide_width=Inches(13.333);prs.slide_height=Inches(7.5)
    for index,(title,bullets,img) in enumerate(slides):
        slide=prs.slides.add_slide(prs.slide_layouts[6]);slide.background.fill.solid();slide.background.fill.fore_color.rgb=RGBColor(248,250,252)
        titlebox=slide.shapes.add_textbox(Inches(.5),Inches(.3),Inches(12.2),Inches(.9));titlebox.text=title;titlebox.text_frame.paragraphs[0].font.size=Pt(30);titlebox.text_frame.paragraphs[0].font.color.rgb=RGBColor(22,71,98)
        box=slide.shapes.add_textbox(Inches(.65),Inches(1.4),Inches(5.1 if img else 11.8),Inches(5.3));tf=box.text_frame;tf.word_wrap=True
        for j,bullet in enumerate(bullets):
            line=tf.paragraphs[0] if j==0 else tf.add_paragraph();line.text=bullet;line.font.size=Pt(22 if img else 24);line.space_after=Pt(18)
        if img:
            iw,ih=ImageReader(str(FIGURES/img)).getSize();width=6.8;height=width*ih/iw
            slide.shapes.add_picture(str(FIGURES/img),Inches(6.05),Inches(1.7+(4.7-height)/2),width=Inches(width))
        footer=slide.shapes.add_textbox(Inches(.6),Inches(7.05),Inches(12),Inches(.25));footer.text=f'G6 Extra Trees · {index+1}/{len(slides)}';footer.text_frame.paragraphs[0].font.size=Pt(10)
    destination=ROOT/'presentation/PM25_Presentation.pptx';destination.parent.mkdir(exist_ok=True);prs.save(destination)
