"""Nested training, robustness, paired tests and held-out evaluation for G6."""
import hashlib
import itertools
import json
import platform
import time
from datetime import datetime, timezone

import joblib
import numpy as np
import pandas as pd
from scipy.stats import rankdata, spearmanr
from sklearn.inspection import permutation_importance
from sklearn.model_selection import ParameterSampler
from statsmodels.stats.multitest import multipletests

from .evaluation import bootstrap_ci, metrics, paired_comparison, rmse
from .model import SEARCH_SPACE, make_model
from .preprocessing import FEATURES
from .settings import CONFIG, FOLDS, OUTPUT, ROOT, SEED, code_hash, hardware, versions

N_TRIALS = 12


def inner_split(frame):
    """Last 20% of training calendar is inner validation, with one full day gap."""
    dates = pd.date_range(frame.date.min(), frame.date.max(), freq='D')
    boundary = dates[int(.8 * len(dates))]
    train = frame[frame.date < boundary-pd.Timedelta(days=1)]
    valid = frame[frame.date >= boundary]
    if len(train) < 2 or len(valid) < 2:
        raise ValueError('Insufficient inner chronological data.')
    return train, valid


def fit_predict(train, valid, parameters):
    model = make_model(SEED, **parameters)
    model.set_params(model__n_jobs=4)
    started = time.perf_counter()
    model.fit(train[FEATURES], train.pm25)
    fit_time = time.perf_counter()-started
    started = time.perf_counter()
    prediction = model.predict(valid[FEATURES])
    return model, prediction, fit_time, time.perf_counter()-started


def main():
    started = time.perf_counter()
    started_utc = datetime.now(timezone.utc).isoformat()
    dev = pd.read_csv(ROOT/'data/processed/development_forecast.csv', parse_dates=['date']).set_index('row_id', drop=False)
    manifest = json.loads((FOLDS/'fold_manifest.json').read_text())
    if hashlib.sha256((ROOT/'data/processed/development_forecast.csv').read_bytes()).hexdigest() != manifest['development_csv_sha256']:
        raise ValueError('Development data changed: regenerate frozen folds.')
    candidates = list(ParameterSampler(SEARCH_SPACE, n_iter=N_TRIALS, random_state=SEED))
    (OUTPUT/'search_candidates.json').write_text(json.dumps(candidates, indent=2), encoding='utf-8')
    rows, hyperparameters, importance, predictions, stability = [], [], [], [], []
    resource = hardware()

    def record(name, scheme, fold, train, valid, prediction, **extra):
        for metric, value in metrics(valid.pm25, prediction).items():
            rows.append(dict(model_id=name, model_group='G6', model_family='ensemble' if name=='extra_trees' else 'baseline',
                dataset_split='future_test' if scheme=='future' else 'validation', cv_scheme=scheme,
                cv_purpose='diagnostic' if scheme=='random_diagnostic' else 'generalization' if scheme in ['spatial','future'] else 'selection',
                cv_repetition=0, cv_fold=fold, niveau='fold', metric=metric, is_primary=metric=='rmse', value=value,
                n_samples=len(valid), n_train=len(train), train_size=1., horizon_step=1, forecast_origin=str(valid.date.min().date()),
                config_rank=1, robustness_variant='reference', delta_vs_reference=0., random_state=SEED,
                hardware=resource, n_features=len(FEATURES)+3 if name=='extra_trees' else 1 if name=='persistence' else 0, **extra))

    def record_config(scheme, fold, train, valid, prediction, rank, variant, reference_rmse, **extra):
        values = metrics(valid.pm25, prediction)
        for metric, value in values.items():
            rows.append(dict(model_id='extra_trees', model_group='G6', model_family='ensemble', dataset_split='validation',
                cv_scheme=scheme, cv_purpose='diagnostic' if scheme=='random_diagnostic' else 'generalization' if scheme=='spatial' else 'selection',
                cv_repetition=0, cv_fold=fold, niveau='fold', metric=metric, is_primary=metric=='rmse', value=value,
                n_samples=len(valid), n_train=len(train), train_size=1., horizon_step=1, config_rank=rank,
                robustness_variant=variant, delta_vs_reference=values['rmse']-reference_rmse if metric=='rmse' else np.nan,
                random_state=SEED, hardware=resource, n_features=len(FEATURES)+3, **extra))

    final_configurations = None
    for scheme, filename in [('temporal','temporal'), ('spatial','spatial'), ('random_diagnostic','standard')]:
        for fold, definition in enumerate(json.loads((FOLDS/f'folds_{filename}.json').read_text())):
            train = dev.loc[definition['train_row_ids']].sort_values(['date','station_id'])
            valid = dev.loc[definition['validation_row_ids']].sort_values(['date','station_id'])
            inner_train, inner_valid = inner_split(train)
            search_started = time.perf_counter()
            ranked = []
            for parameters in candidates:
                _, prediction, _, _ = fit_predict(inner_train, inner_valid, parameters)
                ranked.append((rmse(inner_valid.pm25, prediction), parameters))
            ranked.sort(key=lambda item:item[0])
            search_time = time.perf_counter()-search_started
            top = ranked[:3]
            for rank, (inner_rmse, parameters) in enumerate(top, 1):
                for key, value in parameters.items():
                    hyperparameters.append(dict(model_id='extra_trees', model_group='G6', cv_scheme=scheme,
                        cv_repetition=0, cv_fold=fold, config_rank=rank, is_selected=rank==1,
                        hyperparameter=key.replace('model__',''), value=str(value), inner_rmse=inner_rmse,
                        inner_train_end=str(inner_train.date.max().date()), inner_validation_start=str(inner_valid.date.min().date())))
                model, prediction, fit_time, inference_time = fit_predict(train, valid, parameters)
                reference = rmse(valid.pm25, prediction)
                import io
                buffer = io.BytesIO()
                joblib.dump(model, buffer, compress=3)
                common = dict(fit_time_sec=fit_time, inference_time_sec=inference_time, search_time_sec=search_time,
                              model_size_mb=buffer.tell()/1e6, n_trees=parameters['model__n_estimators'],
                              n_leaves=sum(tree.tree_.n_leaves for tree in model.named_steps['model'].estimators_),
                              fold_file=f'folds_{filename}.json')
                record_config(scheme, fold, train, valid, prediction, rank, 'reference', reference, **common)
                for direction, variant in [(-1,'hp_down'), (1,'hp_up')]:
                    key = 'model__min_samples_leaf'
                    options = SEARCH_SPACE[key]
                    index = options.index(parameters[key])+direction
                    if 0 <= index < len(options):
                        changed = dict(parameters, **{key:options[index]})
                        _, q, ft, it = fit_predict(train, valid, changed)
                        record_config(scheme, fold, train, valid, q, rank, variant, reference,
                            fit_time_sec=ft, inference_time_sec=it, perturbed_parameter='min_samples_leaf',
                            perturbed_value=options[index], reference_parameter=parameters[key])
                if rank != 1:
                    continue
                permutation = permutation_importance(model, valid[FEATURES], valid.pm25,
                    scoring='neg_root_mean_squared_error', n_repeats=3, random_state=SEED, n_jobs=1)
                ranks = rankdata(-permutation.importances_mean, method='average')
                for j, feature in enumerate(FEATURES):
                    importance.append(dict(model_id='extra_trees', model_group='G6', cv_scheme=scheme,
                        cv_repetition=0, cv_fold=fold, method='permutation', is_mandatory=True, feature=feature,
                        importance=permutation.importances_mean[j], importance_std=permutation.importances_std[j],
                        rank=ranks[j], n_repeats=3, notes='Raw input permuted; associated gas indicator recomputed by pipeline.'))
                if scheme=='temporal':
                    for fraction in [.1,.25,.5,.75]:
                        # All sites on a retained date remain together; take earliest calendar dates.
                        dates = np.sort(train.date.unique())
                        keep = dates[:max(1,int(len(dates)*fraction))]
                        subset = train[train.date.isin(keep)]
                        _, q, ft, it = fit_predict(subset, valid, parameters)
                        offset = len(rows)
                        record_config(scheme, fold, subset, valid, q, 1, 'learning_curve', reference,
                                      fit_time_sec=ft, inference_time_sec=it)
                        for row in rows[offset:]:
                            row['train_size'] = fraction
                    # Required outlier-treatment comparison: main study retains plausible extremes.
                    q1, q3 = train.pm25.quantile([.25,.75])
                    bounds = (q1-1.5*(q3-q1), q3+1.5*(q3-q1))
                    subset = train[train.pm25.between(*bounds)]
                    _, q, ft, it = fit_predict(subset, valid, parameters)
                    record_config(scheme, fold, subset, valid, q, 1, 'train_iqr_filter', reference,
                        fit_time_sec=ft, inference_time_sec=it, notes=f'Training-only IQR sensitivity; bounds {bounds}; same unfiltered validation rows.')
                print(f'{scheme} fold {fold+1}/5; top rank {rank}; RMSE {reference:.4f}', flush=True)
            for name, prediction in [('mean_baseline', np.repeat(train.pm25.mean(),len(valid))),
                                     ('persistence',valid.pm25_lag1.fillna(train.pm25.mean()).to_numpy())]:
                record(name, scheme, fold, train, valid, prediction,
                    notes=f'Persistence lag1 coverage {valid.pm25_lag1.notna().mean():.4%}; training mean fallback.' if name=='persistence' else '')
            if scheme=='temporal' and fold==4:
                # Last outer training block lies before its outer validation; no holdout labels used.
                final_configurations = [parameters for _, parameters in top]
            # Save fold data as each fold completes; full outputs are replaced at completion.
            pd.DataFrame(rows).to_csv(OUTPUT/'results.csv', index=False)

    # The future label table is opened only after all selection and diagnostics are complete.
    future = pd.read_csv(ROOT/'data/processed/future_test_reserved.csv',parse_dates=['date']).set_index('row_id',drop=False)
    for rank, parameters in enumerate(final_configurations,1):
        model, prediction, ft, it = fit_predict(dev, future, parameters)
        for key, value in parameters.items():
            hyperparameters.append(dict(model_id='extra_trees',model_group='G6',cv_scheme='future',cv_repetition=0,
                cv_fold=-1,config_rank=rank,is_selected=rank==1,hyperparameter=key.replace('model__',''),
                value=str(value),notes='Frozen using final temporal outer-training inner holdout; all development rows used for final fit.'))
        frame = future[['row_id','date','station_id','latitude','longitude','pm25']+FEATURES].copy()
        frame['prediction'] = prediction
        frame['error'] = prediction-future.pm25
        frame['config_rank'] = rank
        predictions.append(frame)
        if rank==1:
            joblib.dump(model, ROOT/'data/processed/extra_trees.joblib', compress=3)
            record('extra_trees','future',-1,dev,future,prediction,fit_time_sec=ft,inference_time_sec=it,
                model_size_mb=(ROOT/'data/processed/extra_trees.joblib').stat().st_size/1e6,
                n_trees=parameters['model__n_estimators'], n_leaves=sum(t.tree_.n_leaves for t in model.named_steps['model'].estimators_))
    for name, prediction in [('mean_baseline',np.repeat(dev.pm25.mean(),len(future))),
                             ('persistence',future.pm25_lag1.fillna(dev.pm25.mean()).to_numpy())]:
        record(name,'future',-1,dev,future,prediction, notes=f'Lag1 coverage {future.pm25_lag1.notna().mean():.4%}; training mean fallback.' if name=='persistence' else '')
    pd.concat(predictions).to_csv(OUTPUT/'future_predictions.csv',index=False)
    result = pd.DataFrame(rows)
    reference = result[(result.config_rank==1)&result.robustness_variant.eq('reference')]
    aggregates = []
    for _, part in reference[reference.cv_scheme.ne('future')].groupby(['model_id','cv_scheme','metric']):
        low, high = bootstrap_ci(part.value)
        aggregates.append(dict(part.iloc[0],cv_fold=-1,niveau='global',value=part.value.mean(),
            std=part.value.std(ddof=1),ci_lower=low,ci_upper=high,n_samples=part.n_samples.sum(),
            coefficient_of_variation=part.value.std(ddof=1)/abs(part.value.mean()) if abs(part.value.mean())>1e-12 else np.nan,
            fit_time_sec=part.fit_time_sec.mean() if 'fit_time_sec' in part else np.nan,
            notes='Unweighted fold mean; 2000 fold bootstrap draws, seed 42; overlapping folds limit inference.'))
    pd.concat([result,pd.DataFrame(aggregates)],ignore_index=True).to_csv(OUTPUT/'results.csv',index=False)
    pd.DataFrame(hyperparameters).to_csv(OUTPUT/'hyperparameters.csv',index=False)
    importance = pd.DataFrame(importance)
    importance.to_csv(OUTPUT/'feature_importance.csv',index=False)
    comparisons = []
    threshold = .05*dev.pm25.mean()
    for scheme in ['temporal','spatial','random_diagnostic']:
        table = reference[reference.cv_scheme.eq(scheme)&reference.metric.eq('rmse')].pivot(index='cv_fold',columns='model_id',values='value')
        for other in ['mean_baseline','persistence']:
            comparison = paired_comparison(table.extra_trees,table[other])
            comparisons.append(dict(model_id='extra_trees',model_group='G6',comparison_id=f'{scheme}_{other}',
                binome_id=CONFIG['submission_group_code'] or CONFIG['group'], model_a='extra_trees',model_b=other,
                metric='rmse',is_primary_metric=True,comparison_type='paired_wilcoxon',cv_scheme=scheme,
                horizon_step=1,train_size=1.,test_used='wilcoxon',is_baseline_comparison=True,
                practically_relevant_threshold=.05, practical_threshold_ugm3=threshold,
                practically_relevant=abs(comparison['delta'])>=threshold, **comparison))
    comparisons = pd.DataFrame(comparisons)
    comparisons['p_value_corrected'] = multipletests(comparisons.p_value,method='holm')[1]
    comparisons['correction_method'] = 'holm'
    comparisons['significant'] = comparisons.p_value_corrected<.05
    comparisons['notes'] = 'Six baseline comparisons form one Holm family; exact 32 sign permutations; five dependent folds.'
    comparisons.to_csv(OUTPUT/'comparisons.csv',index=False)

    def compare(a,b,axis,label):
        a = a.set_index('feature')['rank']
        b = b.set_index('feature')['rank'].reindex(a.index)
        rho = spearmanr(a,b).statistic
        first,second = set(a.nsmallest(5).index),set(b.nsmallest(5).index)
        overlap = len(first&second)/len(first|second)
        first3,second3 = set(a.nsmallest(3).index),set(b.nsmallest(3).index)
        stability.append(dict(model_group='G6',model_a='extra_trees',model_b='extra_trees',comparison_axis=axis,
            spearman_rho=rho,jaccard_top5=overlap,jaccard_top3=len(first3&second3)/len(first3|second3),
            rho_threshold_met=rho>.8,jaccard_threshold_met=overlap>.6,notes=label))
    for scheme, part in importance.groupby('cv_scheme'):
        for a,b in itertools.combinations(range(5),2):
            compare(part[part.cv_fold.eq(a)],part[part.cv_fold.eq(b)],'across_folds',f'{scheme}: folds {a} vs {b}')
    def average(scheme):
        part = importance[importance.cv_scheme.eq(scheme)].groupby('feature').importance.mean().reset_index()
        part['rank'] = part.importance.rank(ascending=False)
        return part
    for a,b in itertools.combinations(importance.cv_scheme.unique(),2):
        compare(average(a),average(b),'across_schemes',f'{a} vs {b}')
    pd.DataFrame(stability).to_csv(OUTPUT/'ranking_stability.csv',index=False)
    pd.DataFrame([dict(model_id='extra_trees',model_group='G6',description='12-trial nested random search; three top configurations and own-reference perturbations',
        pipeline_hash=code_hash(),library_versions=json.dumps(versions()),python_version=platform.python_version(),hardware=resource,
        search_strategy='random',n_trials=N_TRIALS,search_space_id='G6_instructor_ranges_v1',
        fold_file='folds_temporal.json;folds_spatial.json;folds_standard.json',start_time=started_utc,
        end_time=datetime.now(timezone.utc).isoformat(),random_state=SEED,
        configuration=json.dumps(CONFIG,sort_keys=True),runtime_seconds=time.perf_counter()-started,
        notes='Future previously inspected in original project; no future labels used for selection in this run; final configurations frozen on last temporal inner split.')]).to_csv(OUTPUT/'experiments.csv',index=False)
    print(f'Training complete in {time.perf_counter()-started:.1f} seconds',flush=True)


if __name__=='__main__':
    main()
