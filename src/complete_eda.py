"""Complete schema fields on consistent, explicitly identified EDA populations."""
import json
import numpy as np
import pandas as pd
from scipy.stats import pearsonr, linregress
from statsmodels.tsa.stattools import pacf
from .data import BASE_FEATURES
from .eda import longest_run

UNITS = {'pm25':'ug/m3','AOD':'dimensionless','NO2':'mol/m2','CO':'mol/m2','O3':'mol/m2',
         'temperature_celsius':'degrees Celsius','pressure_mb':'hPa','wind_u':'m/s','wind_v':'m/s'}
FAMILIES = {'pm25':'Target','AOD':'AOD','NO2':'NO2','CO':'CO','O3':'O3'}


def complete(data, output, config):
    frame = data['eda']
    table = pd.read_csv(output/'Exploratory_Data.csv')
    table = table.rename(columns={'count':'n_total','missing_count':'n_missing','missing_pct':'pct_missing',
                                  'q25':'q1','q75':'q3','excess_kurtosis':'kurtosis'})
    numeric = BASE_FEATURES+['pm25']
    corr = frame[numeric].corr()
    for i, row in table.iterrows():
        variable = row.variable
        if row.record_type!='numeric_summary':
            table.loc[i,'type'] = 'id'
            table.loc[i,'unit'] = 'rows'
            table.loc[i,'notes'] = 'Count from global source audit, not a numerical variable distribution.'
            continue
        values = frame[variable].dropna()
        q1,q3 = values.quantile([.25,.75])
        spread = q3-q1
        flags = (values<q1-1.5*spread)|(values>q3+1.5*spread)
        zflags = abs((values-values.mean())/values.std())>3 if values.std()>0 else pd.Series(False,index=values.index)
        table.loc[i,'n_total'] = len(frame)
        table.loc[i,'n_unique'] = values.nunique()
        table.loc[i,'n_duplicates_key'] = frame.duplicated(['date','latitude','longitude','station_id']).sum()
        table.loc[i,'iqr'] = spread
        table.loc[i,'n_out_iqr'] = flags.sum()
        table.loc[i,'pct_out_iqr'] = 100*flags.mean()
        table.loc[i,'n_out_z'] = zflags.sum()
        table.loc[i,'pct_out_z'] = 100*zflags.mean()
        table.loc[i,'type'] = 'numeric'
        table.loc[i,'unit'] = UNITS[variable]
        table.loc[i,'family'] = FAMILIES.get(variable,'Meteorological')
        partners = corr[variable].drop(variable).dropna()
        if len(partners):
            partner = partners.abs().idxmax()
            table.loc[i,'max_abs_corr'] = abs(partners[partner])
            table.loc[i,'corr_partner'] = partner
        if variable!='pm25':
            pair = frame[[variable,'pm25']].dropna()
            if pair[variable].nunique()>1:
                coefficient,p = pearsonr(pair[variable],pair.pm25)
                table.loc[i,'target_assoc'] = f'pearson_r={coefficient:.6g}'
                table.loc[i,'target_pval'] = p
        table.loc[i,'notes'] = 'Development same-day matched population; sample SD; excess kurtosis; pairwise-complete correlations; flags retained. Optional IF/LOF/VIF not used.'
    # Identifiers are audited as categories; coordinates and identifiers never enter the model.
    for variable in ['station_id','sensor_name','id']:
        table = pd.concat([table,pd.DataFrame([dict(variable=variable,record_type='identifier_summary',scope='development_same_day_matched',
            family='ID',type='id',unit='identifier',n_total=len(frame),n_missing=frame[variable].isna().sum(),
            pct_missing=frame[variable].isna().mean()*100,n_unique=frame[variable].nunique(),modalities=frame[variable].nunique(),
            notes='Counts per station in station_summary.csv; excluded from predictive features.')])],ignore_index=True)
    for column,key in [('n_sentinel_low','invalid_low'),('n_sentinel_high','invalid_high')]:
        table.loc[table.variable.eq('pm25'),column] = data['summary'][key]
    table.loc[table.variable.eq('pm25'),'n_removed_total'] = sum(data['summary'][key] for key in ['missing_target','invalid_low','invalid_high'])
    table['model_id']='extra_trees';table['model_group']='G6';table['is_leakage_suspect']=False
    table.to_csv(output/'Exploratory_Data.csv',index=False)
    temporal = pd.read_csv(output/'Exploratory_temporal.csv').rename(columns={
        'station_id':'node_id','observations':'n_records','first_date':'t_min','last_date':'t_max',
        'missing_day_pct':'pct_missing_intervals','acf_lag1_calendar':'acf_lag1','acf_lag7_calendar':'acf_lag7',
        'adf_pvalue':'adf_p','ljung_box_pvalue':'ljung_box_p'})
    ground = data['mapped'][data['mapped'].date.lt(pd.Timestamp(config['test_start']))]
    for i,row in temporal.iterrows():
        part = ground[ground.station_id.eq(row.node_id)].sort_values('date')
        values = part.pm25
        interval = part.date.diff().dropna().dt.total_seconds()
        series = part.set_index('date').pm25.asfreq('D')
        run = longest_run(series)
        temporal.loc[i,'sampling_interval_median_sec'] = interval.median()
        temporal.loc[i,'sampling_interval_std_sec'] = interval.std()
        temporal.loc[i,'acf_lag24'] = series.autocorr(24) if len(part)>25 else np.nan
        if len(run)>=30 and run.nunique()>1:
            temporal.loc[i,'pacf_lag1'] = pacf(run,nlags=1,method='ywm')[1]
        if len(part)>2:
            trend = linregress((part.date-part.date.min()).dt.days,values)
            temporal.loc[i,'trend_slope_per_day'] = trend.slope
            temporal.loc[i,'trend_pval'] = trend.pvalue
        for threshold in [25,50]:
            temporal.loc[i,f'n_days_above_{threshold}'] = values.gt(threshold).sum()
            temporal.loc[i,f'pct_days_above_{threshold}'] = 100*values.gt(threshold).mean()
        temporal.loc[i,'seasonal_amplitude'] = part.groupby(part.date.dt.month).pm25.median().pipe(lambda s:s.max()-s.min())
        temporal.loc[i,'n_cycles_observed'] = int((part.date.max()-part.date.min()).days/365.25)
        temporal.loc[i,'cv_strategy_recommended'] = 'temporal'
        temporal.loc[i,'gap_between_train_test_sec'] = 86400
        matched = frame[frame.station_id.eq(row.node_id)]
        for variable in ['NO2','CO','O3']:
            missing = matched.groupby(matched.date.dt.strftime('%Y-%m'))[variable].apply(lambda s:100*s.isna().mean())
            temporal.loc[i,f'{variable.lower()}_pct_missing_by_month'] = json.dumps(missing.to_dict())
        temporal.loc[i,'notes'] = 'All target diagnostics use mapped development ground history; gas JSON uses same-day matched subset. ACF lag24 is 24 DAYS; diurnal amplitude not identifiable. ADF/PACF/Ljung-Box use longest contiguous run; optional KPSS/PELT/KS not used.'
    temporal['model_id']='extra_trees';temporal['model_group']='G6';temporal['variable']='pm25'
    temporal.to_csv(output/'Exploratory_temporal.csv',index=False)
