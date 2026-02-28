#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from certo_engine.pipeline_validation import validate_raw_rows


def _norm(text: str) -> str:
    return re.sub(r"[^A-Z0-9]+", "_", text.upper()).strip("_")


def _split_values(raw: str) -> List[str]:
    if not raw:
        return []
    return [part.strip() for part in raw.split("|") if part.strip()]


def _to_float(raw: str) -> float | None:
    if raw is None:
        return None
    value = raw.strip()
    if not value:
        return None
    return float(value)


def build_rule(row: Dict[str, str]) -> Dict[str, Any]:
    ingredient = row["ingredient"].strip()
    annex = row["annex"].strip()
    entry = row["entry"].strip()
    status = row["status"].strip()

    checks: List[Dict[str, Any]] = []

    if status == "banned":
        checks.append(
            {
                "kind": "banned_absolute",
                "message": f"{ingredient} is prohibited for cosmetic use.",
            }
        )

    max_concentration = _to_float(row.get("max_concentration_pct", ""))
    if max_concentration is not None:
        checks.append(
            {
                "kind": "max_concentration_pct",
                "value": max_concentration,
                "message": (
                    f"Concentration exceeds maximum permitted level "
                    f"({max_concentration:.4f}%)."
                ),
            }
        )

    allowed_only_categories = _split_values(row.get("allowed_only_categories", ""))
    if allowed_only_categories:
        checks.append(
            {
                "kind": "allowed_only_for_product_categories",
                "values": allowed_only_categories,
                "message": (
                    f"Ingredient only allowed in categories: "
                    f"{', '.join(allowed_only_categories)}."
                ),
            }
        )

    forbidden_categories = _split_values(row.get("forbidden_categories", ""))
    if forbidden_categories:
        checks.append(
            {
                "kind": "forbidden_for_product_categories",
                "values": forbidden_categories,
                "message": (
                    f"Ingredient not allowed in categories: "
                    f"{', '.join(forbidden_categories)}."
                ),
            }
        )

    forbidden_populations = _split_values(row.get("forbidden_populations", ""))
    unless_categories = _split_values(
        row.get("forbidden_populations_unless_categories", "")
    )
    if forbidden_populations:
        checks.append(
            {
                "kind": "forbidden_for_target_populations",
                "values": forbidden_populations,
                "unless_product_categories": unless_categories,
                "message": (
                    f"Ingredient not allowed for target population(s): "
                    f"{', '.join(forbidden_populations)}"
                    + (
                        f" unless category is one of: {', '.join(unless_categories)}."
                        if unless_categories
                        else "."
                    )
                ),
            }
        )

    label_warning = row.get("label_warning", "").strip()
    label_threshold = _to_float(row.get("label_warning_min_concentration_pct", ""))
    if label_warning and label_threshold is not None:
        checks.append(
            {
                "kind": "label_warning_above_or_equal_pct",
                "value": label_threshold,
                "message": (
                    f"Label warning required at >= {label_threshold:.4f}%: "
                    f"{label_warning}"
                ),
            }
        )

    rule = {
        "rule_id": f"ANNEX_{annex}_{entry}_{_norm(ingredient)}",
        "ingredient": ingredient,
        "aliases": _split_values(row.get("aliases", "")),
        "status": status,
        "annex": annex,
        "entry": entry,
        "citations": [f"Regulation (EC) No 1223/2009 - Annex {annex}, Entry {entry}"],
        "legal_excerpt": row.get("legal_excerpt", "").strip(),
        "interpretation_note": row.get("interpretation_note", "").strip(),
        "confidence": {
            "extraction": float(row.get("extraction_confidence", "0")),
            "interpretation": float(row.get("interpretation_confidence", "0")),
            "overall": min(
                float(row.get("extraction_confidence", "0")),
                float(row.get("interpretation_confidence", "0")),
            ),
        },
        "checks": checks,
    }
    return rule


def build_rules(input_path: Path, output_path: Path) -> None:
    rows = list(csv.DictReader(input_path.read_text(encoding="utf-8").splitlines()))
    errors, _warnings = validate_raw_rows(rows)
    if errors:
        joined = "\n".join(f"- {message}" for message in errors)
        raise ValueError(f"raw annex validation failed:\n{joined}")
    rules = [build_rule(row) for row in rows]
    rules.sort(key=lambda item: item["ingredient"].upper())
    output_path.write_text(json.dumps(rules, indent=2), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Compile raw annex rows into machine rules JSON")
    parser.add_argument("--input", default="data/raw_annex_entries.csv")
    parser.add_argument("--output", default="data/rules.json")
    args = parser.parse_args()

    input_path = Path(args.input).resolve()
    output_path = Path(args.output).resolve()

    if not input_path.exists():
        raise SystemExit(f"input file not found: {input_path}")

    build_rules(input_path=input_path, output_path=output_path)
    print(f"wrote {output_path}")


if __name__ == "__main__":
    main()
