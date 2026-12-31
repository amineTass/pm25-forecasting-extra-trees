"""Shared output paths and reproducibility metadata."""
import hashlib
import importlib.metadata
import json
import os
import platform
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / 'src/config/project.json').read_text(encoding='utf-8'))
GROUP = CONFIG['submission_group_code'] or CONFIG['group']
OUTPUT = ROOT / 'results' / GROUP
FIGURES = ROOT / 'figures' / GROUP
FOLDS = ROOT / 'folds' / GROUP
SEED = CONFIG['seed']


def code_hash():
    digest = hashlib.sha256()
    for path in sorted((ROOT / 'src').rglob('*')):
        if path.suffix in {'.py', '.json'}:
            digest.update(path.relative_to(ROOT).as_posix().encode())
            digest.update(path.read_bytes())
    return digest.hexdigest()


def versions():
    names = ['numpy', 'pandas', 'scipy', 'scikit-learn', 'matplotlib',
             'seaborn', 'statsmodels', 'reportlab', 'Pillow', 'python-pptx', 'joblib']
    return {name: importlib.metadata.version(name) for name in names}


def hardware():
    return f'{platform.system()} {platform.machine()}; {os.cpu_count()} logical CPUs; {platform.processor()}; CPU only; 4 training threads'
