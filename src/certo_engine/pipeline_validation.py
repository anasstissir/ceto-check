from __future__ import annotations

from typing import Dict, List, Tuple

REQUIRED_COLUMNS = [
    "ingredient",
    "annex",
    "entry",
    "status",
    "legal_excerpt",
    "interpretation_note",
    "extraction_confidence",
    "interpretation_confidence",
]

ALLOWED_STATUSES = {"banned", "restricted"}


def _to_float(raw: str) -> float | None:
    if raw is None:
        return None
    value = raw.strip()
    if not value:
        return None
    try:
        return float(value)
    except ValueError:
        return None


def _is_missing(row: Dict[str, str], key: str) -> bool:
    return key not in row or not (row.get(key) or "").strip()


def _validate_confidence(
    value: float | None, *, row_number: int, field: str, errors: List[str]
) -> None:
    if value is None:
        errors.append(f"row {row_number}: {field} must be a numeric value in [0, 1].")
        return
    if value < 0 or value > 1:
        errors.append(f"row {row_number}: {field}={value} is outside [0, 1].")


def _validate_percentage(
    value: float | None, *, row_number: int, field: str, errors: List[str]
) -> None:
    if value is None:
        errors.append(f"row {row_number}: {field} must be numeric.")
        return
    if value < 0 or value > 100:
        errors.append(f"row {row_number}: {field}={value} must be in [0, 100].")


def validate_raw_rows(rows: List[Dict[str, str]]) -> Tuple[List[str], List[str]]:
    errors: List[str] = []
    warnings: List[str] = []

    for i, row in enumerate(rows, start=2):
        for column in REQUIRED_COLUMNS:
            if _is_missing(row, column):
                errors.append(f"row {i}: missing required column value '{column}'.")

        status = (row.get("status") or "").strip()
        if status and status not in ALLOWED_STATUSES:
            errors.append(f"row {i}: status must be one of {sorted(ALLOWED_STATUSES)}.")

        extraction_confidence = _to_float(row.get("extraction_confidence", ""))
        interpretation_confidence = _to_float(row.get("interpretation_confidence", ""))
        _validate_confidence(
            extraction_confidence,
            row_number=i,
            field="extraction_confidence",
            errors=errors,
        )
        _validate_confidence(
            interpretation_confidence,
            row_number=i,
            field="interpretation_confidence",
            errors=errors,
        )

        max_concentration_raw = (row.get("max_concentration_pct") or "").strip()
        if max_concentration_raw:
            _validate_percentage(
                _to_float(max_concentration_raw),
                row_number=i,
                field="max_concentration_pct",
                errors=errors,
            )

        label_warning = (row.get("label_warning") or "").strip()
        label_threshold_raw = (row.get("label_warning_min_concentration_pct") or "").strip()
        if label_warning and not label_threshold_raw:
            errors.append(
                f"row {i}: label_warning is set but label_warning_min_concentration_pct is empty."
            )
        if label_threshold_raw and not label_warning:
            errors.append(
                f"row {i}: label_warning_min_concentration_pct is set but label_warning is empty."
            )
        if label_threshold_raw:
            _validate_percentage(
                _to_float(label_threshold_raw),
                row_number=i,
                field="label_warning_min_concentration_pct",
                errors=errors,
            )

        forbidden_populations = (row.get("forbidden_populations") or "").strip()
        forbidden_unless = (
            row.get("forbidden_populations_unless_categories") or ""
        ).strip()
        if forbidden_unless and not forbidden_populations:
            errors.append(
                "row "
                f"{i}: forbidden_populations_unless_categories is set without forbidden_populations."
            )

        if status == "restricted":
            has_any_restriction = any(
                [
                    max_concentration_raw,
                    (row.get("allowed_only_categories") or "").strip(),
                    (row.get("forbidden_categories") or "").strip(),
                    forbidden_populations,
                    label_warning,
                ]
            )
            if not has_any_restriction:
                warnings.append(
                    f"row {i}: status is restricted but no explicit machine restriction is set."
                )

    return errors, warnings
