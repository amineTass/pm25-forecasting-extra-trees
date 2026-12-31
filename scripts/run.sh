#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m unittest discover -s scripts/tests -v
.venv/bin/python -m src.run
.venv/bin/python -m src.train
.venv/bin/python -m src.package_results

.venv/bin/python -m scripts.check_submission
