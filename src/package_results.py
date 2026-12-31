"""Consolidate the executed study and generate the required report and slides."""
import json
import hashlib
import subprocess
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from .schemas import SCHEMAS
from .settings import FIGURES, GROUP, OUTPUT, ROOT


def main():
    result = pd.read_csv(OUTPUT/'results.csv')
    hp = pd.read_csv(OUTPUT/'hyperparameters.csv')
    importance = pd.read_csv(OUTPUT/'feature_importance.csv')
    comparisons = pd.read_csv(OUTPUT/'comparisons.csv')
    stability = pd.read_csv(OUTPUT/'ranking_stability.csv')
    predictions = pd.read_csv(OUTPUT/'future_predictions.csv',parse_dates=['date'])
    future = predictions[predictions.config_rank.eq(1)].copy()
    audit = json.loads((OUTPUT/'audit.json').read_text())
    findings = json.loads((OUTPUT/'eda_findings.json').read_text())
    reference = result[result.niveau.eq('fold')&result.robustness_variant.eq('reference')&result.config_rank.eq(1)]
    aggregate = result[result.niveau.eq('global')]
    summary = aggregate[aggregate.metric.eq('rmse')].pivot(index='cv_scheme',columns='model_id',values='value')
    future_scores = reference[reference.cv_scheme.eq('future')&reference.metric.eq('rmse')].set_index('model_id').value
    monthly = future.assign(month=future.date.dt.strftime('%Y-%m')).groupby('month').error.agg(n='size',rmse=lambda s:np.sqrt(np.mean(s*s)),mae=lambda s:s.abs().mean())
    monthly.to_csv(OUTPUT/'monthly_future_rmse.csv')
    future['season'] = future.date.dt.month.map({12:'DJF',1:'DJF',2:'DJF',3:'MAM',4:'MAM',5:'MAM',6:'JJA',7:'JJA',8:'JJA',9:'SON',10:'SON',11:'SON'})
    future['level'] = np.select([future.pm25.lt(10),future.pm25.le(25),future.pm25.le(50)],['low (<10)','medium (10-25)','high (25-50)'],default='extreme (>50)')
    errors = {}
    for name,column in [('station','station_id'),('season','season'),('level','level')]:
        table = future.groupby(column,observed=True).error.agg(n='size',rmse=lambda s:np.sqrt(np.mean(s*s)),mae=lambda s:s.abs().mean(),bias='mean').reset_index().rename(columns={column:'group'})
        errors[name] = table;table.to_csv(OUTPUT/f'error_by_{name}.csv',index=False)
    curve = result[result.model_id.eq('extra_trees')&result.cv_scheme.eq('temporal')&result.niveau.eq('fold')&result.metric.eq('rmse')&result.config_rank.eq(1)&result.robustness_variant.isin(['reference','learning_curve'])].groupby('train_size').value.agg(['mean','std'])
    curve['improvement_to_next_pct'] = 100*(curve['mean']-curve['mean'].shift(-1))/curve['mean']
    plateau = next((curve.index[j] for j in range(len(curve)-1) if (curve.improvement_to_next_pct.iloc[j:-1]<5).all()),None)
    curve['plateau_reached'] = False
    if plateau is not None:curve.loc[plateau:,'plateau_reached'] = True
    curve.to_csv(OUTPUT/'learning_curve.csv')
    robustness = result[result.model_id.eq('extra_trees')&result.metric.eq('rmse')&result.robustness_variant.isin(['hp_up','hp_down'])].copy()
    own = result[result.model_id.eq('extra_trees')&result.metric.eq('rmse')&result.robustness_variant.eq('reference')&result.cv_scheme.ne('future')][['cv_scheme','cv_fold','config_rank','value']].rename(columns={'value':'reference_rmse'})
    robustness = robustness.merge(own,on=['cv_scheme','cv_fold','config_rank'],validate='many_to_one')
    robustness['relative_change_pct'] = 100*robustness.delta_vs_reference/robustness.reference_rmse
    robustness['robustness_verdict'] = np.where(robustness.relative_change_pct.abs()<5,'change below 5%','sensitive (change >=5%)')
    robustness[['cv_scheme','cv_fold','config_rank','robustness_variant','reference_rmse','value','delta_vs_reference','relative_change_pct','robustness_verdict']].to_csv(OUTPUT/'hyperparameter_robustness.csv',index=False)
    verdicts = robustness.groupby(['cv_scheme','cv_fold','config_rank']).relative_change_pct.apply(lambda s:'sensitive (change >=5%)' if s.abs().max()>=5 else 'change below 5%')
    hp['robustness_verdict'] = [verdicts.get((r.cv_scheme,r.cv_fold,r.config_rank),'Final frozen configuration') for r in hp.itertuples()]
    hp.to_csv(OUTPUT/'hyperparameters.csv',index=False)
    outlier = result[result.robustness_variant.eq('train_iqr_filter')&result.niveau.eq('fold')]
    outlier.to_csv(OUTPUT/'outlier_sensitivity.csv',index=False)
    gaps = []
    for other in ['temporal','spatial']:
        gaps.append(dict(model_id='extra_trees',model_group='G6',comparison_id=f'optimism_gap_{other}',model_a='extra_trees',model_b='extra_trees',metric='rmse',is_primary_metric=True,comparison_type=f'optimism_gap_{other}',horizon_step=1,train_size=1.,mean_a=summary.loc['random_diagnostic','extra_trees'],mean_b=summary.loc[other,'extra_trees'],delta=summary.loc['random_diagnostic','extra_trees']-summary.loc[other,'extra_trees'],notes='Difference of scheme means; distinct validation populations, no paired-fold significance test.'))
    comparisons = pd.concat([comparisons[comparisons.comparison_type.eq('paired_wilcoxon')],pd.DataFrame(gaps)],ignore_index=True)
    comparisons.to_csv(OUTPUT/'comparisons.csv',index=False)
    # Section 8 assigns ablations to seven reference models, which do not include G6.
    pd.DataFrame(columns=SCHEMAS['ablation'].split()).to_csv(OUTPUT/'ablation.csv',index=False)
    cases = []
    for label in ['low (<10)','medium (10-25)','high (25-50)','extreme (>50)']:
        part = future[future.level.eq(label)]
        if not part.empty:
            selected = part.loc[(part.pm25-part.pm25.median()).abs().idxmin()];cases.append((label,int(selected.row_id)))
    cases.append(('largest_error',int(future.loc[future.error.abs().idxmax(),'row_id'])))
    local = pd.concat([predictions[predictions.row_id.eq(row)].assign(case=label) for label,row in cases])
    local.to_csv(OUTPUT/'representative_cases.csv',index=False)

    plt.figure(figsize=(8,3.7));summary.plot.bar(ax=plt.gca());plt.ylabel('RMSE (µg/m³)');plt.xticks(rotation=0);plt.xlabel('Validation scheme');plt.tight_layout();plt.savefig(FIGURES/'09_model_rmse.png');plt.close()
    plt.figure(figsize=(8,3.5));plt.plot(monthly.index,monthly.rmse,marker='o');plt.ylabel('Future RMSE (µg/m³)');plt.xticks(rotation=45,ha='right');plt.tight_layout();plt.savefig(FIGURES/'10_monthly_rmse.png');plt.close()
    fig,axes=plt.subplots(1,2,figsize=(9,3.4));axes[0].scatter(future.pm25,future.error,s=4,alpha=.3);axes[0].axhline(0,color='gray');axes[0].set(xlabel='Observed PM2.5 (µg/m³)',ylabel='Prediction minus observation',title='Future residuals');axes[1].hist(future.error,bins=60);axes[1].set(xlabel='Error (µg/m³)',ylabel='Rows');fig.tight_layout();fig.savefig(FIGURES/'11_residuals.png');plt.close(fig)
    ti=importance[importance.cv_scheme.eq('temporal')].groupby('feature').importance.mean().sort_values()
    plt.figure(figsize=(8,4.4));ti.plot.barh();plt.xlabel('Mean validation RMSE increase (µg/m³)');plt.title('Temporal-fold permutation importance');plt.tight_layout();plt.savefig(FIGURES/'12_importance.png');plt.close()
    plt.figure(figsize=(7,3.7));plt.errorbar(curve.index,curve['mean'],yerr=curve['std'],marker='o',capsize=4);plt.xlabel('Fraction of outer training calendar');plt.ylabel('Temporal RMSE mean ± SD');plt.xticks(curve.index);plt.tight_layout();plt.savefig(FIGURES/'13_learning_curve.png');plt.close()
    sites=future.groupby('station_id').agg(latitude=('latitude','first'),longitude=('longitude','first'),rmse=('error',lambda s:np.sqrt(np.mean(s*s))))
    plt.figure(figsize=(7,3.6));points=plt.scatter(sites.longitude,sites.latitude,c=sites.rmse,s=25,cmap='viridis');plt.colorbar(points,label='Future RMSE (µg/m³)');plt.xlabel('Longitude (degrees)');plt.ylabel('Latitude (degrees)');plt.title('Station-level errors; no geographic basemap');plt.tight_layout();plt.savefig(FIGURES/'14_station_errors.png');plt.close()

    experiments=pd.read_csv(OUTPUT/'experiments.csv')
    commit=subprocess.run(['git','rev-parse','HEAD'],cwd=ROOT,capture_output=True,text=True)
    if commit.returncode==0 and ('git_commit' not in experiments or experiments.git_commit.isna().all()):
        experiments['git_commit']=commit.stdout.strip()
    report_hash=hashlib.sha256()
    for name in ['package_results.py','report.py','schemas.py']:
        report_hash.update((ROOT/'src'/name).read_bytes())
    experiments['report_source_hash']=report_hash.hexdigest()
    experiments.to_csv(OUTPUT/'experiments.csv',index=False)
    consolidated=ROOT/'results/consolidated';consolidated.mkdir(parents=True,exist_ok=True)
    for name,columns in SCHEMAS.items():
        path=OUTPUT/f'{name}.csv';table=pd.read_csv(path)
        for column in columns.split():
            if column not in table:table[column]=np.nan
        table=table[columns.split()+[c for c in table if c not in columns.split()]]
        table.to_csv(path,index=False);table.insert(0,'group',GROUP);table.to_csv(consolidated/path.name,index=False)
    from .report import make_report
    make_report(dict(result=result,hp=hp,importance=importance,comparisons=comparisons,stability=stability,future=future,
        audit=audit,findings=findings,reference=reference,aggregate=aggregate,summary=summary,future_scores=future_scores,
        monthly=monthly,errors=errors,curve=curve,plateau=plateau,robustness=robustness,outlier=outlier,local=local))


if __name__=='__main__':main()
