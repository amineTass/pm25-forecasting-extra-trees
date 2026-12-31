"""Metrics and paired fold-level uncertainty; seeds are independent of call order."""
import itertools
import numpy as np
from scipy.stats import rankdata, wilcoxon
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from .settings import SEED


def rmse(y, prediction):
    return float(np.sqrt(mean_squared_error(y, prediction)))


def metrics(y, prediction):
    y, prediction = np.asarray(y), np.asarray(prediction)
    return {'rmse': rmse(y, prediction), 'mae': mean_absolute_error(y, prediction),
            'r2': r2_score(y, prediction), 'mape': 100 * np.mean(np.abs(y-prediction)/y)}


def bootstrap_ci(values):
    values = np.asarray(values, dtype=float)
    draws = np.random.default_rng(SEED).choice(values, (2000, len(values)), replace=True)
    return np.quantile(draws.mean(axis=1), [.025, .975])


def paired_comparison(a, b):
    delta = np.asarray(a) - np.asarray(b)
    nonzero = delta[delta != 0]
    if len(nonzero):
        pvalue = wilcoxon(delta, method='auto').pvalue
        ranks = rankdata(np.abs(nonzero))
        effect = np.sum(np.sign(nonzero)*ranks)/ranks.sum()
    else:
        pvalue, effect = 1., 0.
    # With five pairs, enumerate all 32 sign assignments instead of approximating them.
    signs = np.array(list(itertools.product([-1, 1], repeat=len(delta))))
    permutation_p = np.mean(np.abs((signs*delta).mean(axis=1)) >= abs(delta.mean())-1e-12)
    low, high = bootstrap_ci(delta)
    return dict(mean_a=np.mean(a), mean_b=np.mean(b), delta=delta.mean(),
                delta_ci_lower=low, delta_ci_upper=high, p_value=pvalue,
                effect_size_type='rank_biserial', effect_size=effect,
                permutation_p=permutation_p, n_permutations=len(signs), bootstrap_n=2000)
