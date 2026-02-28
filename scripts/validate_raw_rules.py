#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from certo_engine.pipeline_validation import validate_raw_rows


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Validate extracted annex CSV before rule compilation"
    )
    parser.add_argument("--input", default="data/raw_annex_entries.csv")
    args = parser.parse_args()

    input_path = Path(args.input).resolve()
    if not input_path.exists():
        raise SystemExit(f"input file not found: {input_path}")

    rows = list(csv.DictReader(input_path.read_text(encoding="utf-8").splitlines()))
    errors, warnings = validate_raw_rows(rows)

    for warning in warnings:
        print(f"WARNING: {warning}")
    for error in errors:
        print(f"ERROR: {error}")

    if errors:
        raise SystemExit(1)
    print(f"validation passed ({len(rows)} rows)")


if __name__ == "__main__":
    main()
