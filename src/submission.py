"""Publish template filenames from the canonical G6 artifacts without refitting."""
import shutil
from .schemas import SCHEMAS
from .settings import FIGURES, FOLDS, OUTPUT, ROOT


def template_copies(stage='all'):
    """Return source/destination pairs; grouped files remain the source of truth."""
    pairs = []
    if stage in {'eda', 'all'}:
        pairs += [(OUTPUT / f'{name}.csv', ROOT / 'results' / f'{name}.csv')
                  for name in ['Exploratory_Data', 'Exploratory_temporal']]
        pairs += [(p, ROOT / 'folds' / p.name) for p in FOLDS.glob('*.json')]
        pairs += [(FOLDS / 'fold_overview.csv', ROOT / 'folds/fold_overview.csv')]
        pairs += [(FIGURES / source, ROOT / 'figures' / target) for source, target in [
            ('01_distributions.png', 'eda_histogrammes.png'),
            ('04_correlations.png', 'correlation_matrix.png'),
            ('03_temporal_patterns.png', 'temporal_patterns.png'),
            ('06_time_diagnostics.png', 'acf_pacf.png'),
            ('05_missingness.png', 'missingness.png')]]
    if stage == 'all':
        pairs += [(OUTPUT / f'{name}.csv', ROOT / 'results' / f'{name}.csv')
                  for name in SCHEMAS if not name.startswith('Exploratory_')]
        pairs += [(FIGURES / source, ROOT / 'figures' / target) for source, target in [
            ('09_model_rmse.png', 'model_comparison.png'),
            ('13_learning_curve.png', 'robustness_plot.png'),
            ('12_importance.png', 'feature_importance.png'),
            ('11_residuals.png', 'residuals.png')]]
        pairs += [(ROOT / 'reports/PM25_Report.pdf', ROOT / 'reports/technical_report.pdf'),
                  (ROOT / 'presentation/PM25_Presentation.pptx', ROOT / 'presentation/slides.pptx')]
    return pairs


def publish_template(stage='all'):
    for source, destination in template_copies(stage):
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)


if __name__ == '__main__':
    publish_template()
