import csv
import unittest
from pathlib import Path

from certo_engine.pipeline_validation import validate_raw_rows


def _read_rows(path: Path):
    return list(csv.DictReader(path.read_text(encoding="utf-8").splitlines()))


class PipelineValidationTests(unittest.TestCase):
    def test_current_dataset_is_valid(self) -> None:
        root = Path(__file__).resolve().parents[1]
        rows = _read_rows(root / "data" / "raw_annex_entries.csv")
        errors, _warnings = validate_raw_rows(rows)
        self.assertEqual(errors, [])

    def test_invalid_confidence_is_rejected(self) -> None:
        row = {
            "ingredient": "X",
            "annex": "V",
            "entry": "1",
            "status": "restricted",
            "max_concentration_pct": "1.0",
            "allowed_only_categories": "",
            "forbidden_categories": "",
            "forbidden_populations": "",
            "forbidden_populations_unless_categories": "",
            "label_warning": "",
            "label_warning_min_concentration_pct": "",
            "legal_excerpt": "excerpt",
            "interpretation_note": "note",
            "extraction_confidence": "1.2",
            "interpretation_confidence": "0.8",
        }
        errors, _warnings = validate_raw_rows([row])
        self.assertTrue(any("outside [0, 1]" in error for error in errors))

    def test_label_threshold_without_warning_is_rejected(self) -> None:
        row = {
            "ingredient": "Y",
            "annex": "V",
            "entry": "2",
            "status": "restricted",
            "max_concentration_pct": "0.2",
            "allowed_only_categories": "",
            "forbidden_categories": "",
            "forbidden_populations": "",
            "forbidden_populations_unless_categories": "",
            "label_warning": "",
            "label_warning_min_concentration_pct": "0.05",
            "legal_excerpt": "excerpt",
            "interpretation_note": "note",
            "extraction_confidence": "0.9",
            "interpretation_confidence": "0.9",
        }
        errors, _warnings = validate_raw_rows([row])
        self.assertTrue(any("label_warning_min_concentration_pct is set" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
