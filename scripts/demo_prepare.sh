#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

echo "[1/3] Validating raw extraction rows..."
python3 scripts/validate_raw_rules.py --input data/raw_annex_entries.csv

echo "[2/3] Building rules.json..."
python3 scripts/build_rules.py --input data/raw_annex_entries.csv --output data/rules.json

echo "[3/3] Running tests..."
PYTHONPATH=src python3 -m unittest discover -s tests -v

echo "Done. Project is demo-ready."
