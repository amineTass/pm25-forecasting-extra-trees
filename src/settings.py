"""Shared output paths and reproducibility metadata."""
import hashlib
import importlib.metadata
import json
import os
import platform
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / 'src/config/project.json').read_text(encoding='utf-8'))
GROUP = CONFIG['submission_group_code'] or CONFIG['group']
OUTPUT = ROOT / 'results' / GROUP
FIGURES = ROOT / 'figures' / GROUP
FOLDS = ROOT / 'folds' / GROUP
SEED = CONFIG['seed']


def git_revision():
    """Capture the training checkout at fit time, including uncommitted changes."""
    try:
        commit = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT,
                                capture_output=True, text=True)
        status = subprocess.run(['git', 'status', '--porcelain', '--untracked-files=normal'],
                                cwd=ROOT, capture_output=True, text=True)
    except FileNotFoundError:
        return dict(git_commit=None, git_dirty=None)
    return dict(git_commit=commit.stdout.strip() if commit.returncode == 0 else None,
                git_dirty=bool(status.stdout.strip()) if status.returncode == 0 else None)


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
