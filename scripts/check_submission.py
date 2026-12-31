"""Check template artifacts, measured scores, folds and executed notebooks."""
import hashlib
import json
import re
import zipfile
import numpy as np
import pandas as pd
from src.evaluation import metrics
from src.schemas import SCHEMAS
from src.settings import FOLDS, GROUP, OUTPUT, ROOT
from src.splits import verify_frozen_inputs
from src.submission import template_copies


def check_future_scores():
    saved = pd.read_csv(OUTPUT / 'results.csv')
    predictions = pd.read_csv(OUTPUT / 'future_predictions.csv')
    selected = predictions[predictions.config_rank.eq(1)]
    assert selected.row_id.is_unique, 'Duplicate future prediction rows'
    assert pd.to_datetime(selected.date).ge('2025-01-01').all(), 'Invalid future dates'
    actual = metrics(selected.pm25, selected.prediction)
    rows = saved[saved.model_id.eq('extra_trees') & saved.cv_scheme.eq('future') &
                 saved.config_rank.eq(1) & saved.robustness_variant.eq('reference')]
    for metric, score in actual.items():
        row = rows[rows.metric.eq(metric)]
        assert len(row) == 1, f'Missing/duplicate future {metric}'
        assert np.isclose(score, row.value.iloc[0]), f'Future {metric} differs from predictions'
        assert int(row.n_samples.iloc[0]) == len(selected), 'Future sample count differs'
    print(f'PASS: future scores match {len(selected):,} saved predictions (RMSE {actual["rmse"]:.6f}).')


def main():
    for name, columns in SCHEMAS.items():
        table = pd.read_csv(OUTPUT / f'{name}.csv')
        assert set(columns.split()).issubset(table.columns), f'{name}: missing schema columns'
        if name != 'ablation':
            assert len(table), f'{name}: empty required evidence'
        consolidated = pd.read_csv(ROOT / 'results/consolidated' / f'{name}.csv')
        assert consolidated['group'].eq(GROUP).all(), f'{name}: incorrect group'
        pd.testing.assert_frame_equal(table, consolidated.drop(columns='group'), check_dtype=False)
    print('PASS: all nine standardized CSV schemas and consolidated copies.')

    for source, destination in template_copies():
        assert source.is_file() and destination.is_file(), f'Missing template artifact: {destination}'
        assert source.read_bytes() == destination.read_bytes(), f'Stale template copy: {destination}'
    manifest = json.loads((FOLDS / 'fold_manifest.json').read_text())
    for name, expected in manifest['folds'].items():
        assert hashlib.sha256((FOLDS / name).read_bytes()).hexdigest() == expected, f'Edited fold: {name}'
        for fold in json.loads((FOLDS / name).read_text()):
            assert not set(fold['train_row_ids']) & set(fold['validation_row_ids']), f'Overlapping rows: {name}'
    development = ROOT / 'data/processed/development_forecast.csv'
    if development.exists():
        verify_frozen_inputs(development, FOLDS)
    print('PASS: template copies, frozen fold hashes and disjoint row membership.')

    check_future_scores()
    for name in ['01_eda.ipynb', '02_timeseries.ipynb', '03_test_models.ipynb']:
        notebook = json.loads((ROOT / 'notebooks' / name).read_text(encoding='utf-8'))
        for cell in notebook['cells']:
            if cell['cell_type'] == 'code' and ''.join(cell['source']).strip():
                assert cell.get('execution_count') is not None, f'Unexecuted cell: {name}'
                assert not any(o.get('output_type') == 'error' for o in cell.get('outputs', [])), f'Notebook error: {name}'
    assert (ROOT / 'reports/technical_report.pdf').read_bytes().startswith(b'%PDF'), 'Invalid report PDF'
    with zipfile.ZipFile(ROOT / 'presentation/slides.pptx') as archive:
        slides = [n for n in archive.namelist() if re.fullmatch(r'ppt/slides/slide\d+\.xml', n)]
        assert 10 <= len(slides) <= 15, 'Unexpected presentation slide count'
    for path in [ROOT / 'README.md', *sorted((ROOT / 'docs').glob('*.md'))]:
        for target in re.findall(r'\]\(([^)]+)\)', path.read_text(encoding='utf-8')):
            if '://' not in target and not target.startswith('#'):
                assert (path.parent / target.split('#')[0]).exists(), f'Broken link in {path.name}: {target}'
    print('PASS: three executed notebooks, report PDF, slides and documentation links.')
    print('Submission artifacts verified. External group results and Google Sheet submission are not certified by this check.')


if __name__ == '__main__':
    main()
