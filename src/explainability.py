"""Feature-ranking comparisons shared by training and the template launcher."""
import itertools
import pandas as pd
from scipy.stats import spearmanr


def ranking_stability(importance):
    rows = []

    def compare(a, b, axis, label):
        a = a.set_index('feature')['rank']
        b = b.set_index('feature')['rank'].reindex(a.index)
        rho = spearmanr(a, b).statistic
        first, second = set(a.nsmallest(5).index), set(b.nsmallest(5).index)
        overlap = len(first & second) / len(first | second)
        first3, second3 = set(a.nsmallest(3).index), set(b.nsmallest(3).index)
        rows.append(dict(model_group='G6', model_a='extra_trees', model_b='extra_trees',
            comparison_axis=axis, spearman_rho=rho, jaccard_top5=overlap,
            jaccard_top3=len(first3 & second3) / len(first3 | second3),
            rho_threshold_met=rho > .8, jaccard_threshold_met=overlap > .6, notes=label))

    for scheme, part in importance.groupby('cv_scheme'):
        for a, b in itertools.combinations(sorted(part.cv_fold.unique()), 2):
            compare(part[part.cv_fold.eq(a)], part[part.cv_fold.eq(b)],
                    'across_folds', f'{scheme}: folds {a} vs {b}')

    def average(scheme):
        part = importance[importance.cv_scheme.eq(scheme)].groupby('feature').importance.mean().reset_index()
        part['rank'] = part.importance.rank(ascending=False)
        return part

    for a, b in itertools.combinations(importance.cv_scheme.unique(), 2):
        compare(average(a), average(b), 'across_schemes', f'{a} vs {b}')
    return pd.DataFrame(rows)


def main():
    from .settings import OUTPUT
    importance = pd.read_csv(OUTPUT / 'feature_importance.csv')
    ranking_stability(importance).to_csv(OUTPUT / 'ranking_stability.csv', index=False)
    print('Ranking stability regenerated from measured validation permutation importances.')


if __name__ == '__main__':
    main()
