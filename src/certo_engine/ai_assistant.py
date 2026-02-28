from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Dict, Optional


@dataclass
class ExtractionSuggestion:
    backend: str
    row: Dict[str, str]
    notes: str

    def to_dict(self) -> Dict[str, Any]:
        return {"backend": self.backend, "row": self.row, "notes": self.notes}


class AIExtractionAssistant:
    """
    AI-assisted extraction helper for legal text -> normalized CSV row schema.

    Runtime behavior:
    - `backend="openai"` uses the OpenAI Responses API if OPENAI_API_KEY is set.
    - Any API error falls back to deterministic heuristic extraction.
    """

    def __init__(self, backend: Optional[str] = None) -> None:
        inferred = "openai" if os.getenv("OPENAI_API_KEY") else "heuristic"
        self.backend = (backend or inferred).strip().lower()

    def suggest_row(
        self,
        *,
        legal_text: str,
        ingredient_hint: str = "",
        annex_hint: str = "",
        entry_hint: str = "",
    ) -> ExtractionSuggestion:
        if self.backend == "openai":
            try:
                return self._suggest_openai(
                    legal_text=legal_text,
                    ingredient_hint=ingredient_hint,
                    annex_hint=annex_hint,
                    entry_hint=entry_hint,
                )
            except Exception as exc:
                heuristic = self._suggest_heuristic(
                    legal_text=legal_text,
                    ingredient_hint=ingredient_hint,
                    annex_hint=annex_hint,
                    entry_hint=entry_hint,
                )
                heuristic.notes += f" OpenAI call failed; heuristic fallback used ({exc})."
                return heuristic

        return self._suggest_heuristic(
            legal_text=legal_text,
            ingredient_hint=ingredient_hint,
            annex_hint=annex_hint,
            entry_hint=entry_hint,
        )

    def _suggest_heuristic(
        self,
        *,
        legal_text: str,
        ingredient_hint: str,
        annex_hint: str,
        entry_hint: str,
    ) -> ExtractionSuggestion:
        text = legal_text.strip()
        low = text.lower()

        status = "restricted"
        if (
            "prohibited" in low
            or "shall not be used" in low
            or "annex ii" in low
            or "must not be used" in low
        ):
            status = "banned"

        max_concentration = ""
        pct_match = re.search(r"(?:up to|not exceed(?:ing)?)\s+([0-9]+(?:\.[0-9]+)?)\s*%", low)
        if pct_match:
            max_concentration = pct_match.group(1)
        else:
            bare_match = re.search(r"([0-9]+(?:\.[0-9]+)?)\s*%\s*(?:max|maximum|w\/w)", low)
            if bare_match:
                max_concentration = bare_match.group(1)

        allowed_only_categories = ""
        if "rinse-off" in low or "rinse off" in low:
            allowed_only_categories = "rinse_off"

        forbidden_populations = ""
        forbidden_populations_unless_categories = ""
        if "children under 3" in low or "children under three" in low:
            forbidden_populations = "children_under_3"
            if "except shampoo" in low or "except in shampoos" in low:
                forbidden_populations_unless_categories = "shampoo"

        label_warning = ""
        label_warning_min = ""
        label_match = re.search(r"contains\s+([a-z0-9\\-\\s]+)", text, re.IGNORECASE)
        if label_match:
            label_warning = f"Contains {label_match.group(1).strip()}"
            threshold = re.search(r"(?:above|over|>=?)\s*([0-9]+(?:\.[0-9]+)?)\s*%", low)
            if threshold:
                label_warning_min = threshold.group(1)

        extraction_confidence = 0.6
        extraction_confidence += 0.15 if max_concentration else 0.0
        extraction_confidence += 0.1 if status == "banned" else 0.0
        extraction_confidence += 0.1 if allowed_only_categories else 0.0
        extraction_confidence = min(0.98, extraction_confidence)

        interpretation_confidence = 0.55
        interpretation_confidence += 0.1 if forbidden_populations else 0.0
        interpretation_confidence += 0.1 if label_warning else 0.0
        interpretation_confidence = min(0.95, interpretation_confidence)

        row = {
            "ingredient": ingredient_hint.strip() or "UNKNOWN_INGREDIENT",
            "aliases": "",
            "annex": annex_hint.strip() or "UNKNOWN",
            "entry": entry_hint.strip() or "UNKNOWN",
            "status": status,
            "max_concentration_pct": max_concentration,
            "allowed_only_categories": allowed_only_categories,
            "forbidden_categories": "",
            "forbidden_populations": forbidden_populations,
            "forbidden_populations_unless_categories": forbidden_populations_unless_categories,
            "label_warning": label_warning,
            "label_warning_min_concentration_pct": label_warning_min,
            "legal_excerpt": text[:400],
            "interpretation_note": "Heuristic AI draft. Human legal validation required.",
            "extraction_confidence": f"{extraction_confidence:.2f}",
            "interpretation_confidence": f"{interpretation_confidence:.2f}",
        }

        return ExtractionSuggestion(
            backend="heuristic",
            row=row,
            notes="Heuristic extraction completed. Review before merging into dataset.",
        )

    def _suggest_openai(
        self,
        *,
        legal_text: str,
        ingredient_hint: str,
        annex_hint: str,
        entry_hint: str,
    ) -> ExtractionSuggestion:
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY is not set")

        model = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
        prompt = (
            "Extract one normalized rule row from this legal excerpt.\n"
            "Return strict JSON object with fields:\n"
            "ingredient, aliases, annex, entry, status, max_concentration_pct, "
            "allowed_only_categories, forbidden_categories, forbidden_populations, "
            "forbidden_populations_unless_categories, label_warning, "
            "label_warning_min_concentration_pct, legal_excerpt, interpretation_note, "
            "extraction_confidence, interpretation_confidence.\n"
            "Use 'banned' or 'restricted' only for status.\n"
            "Use pipe-separated lists for multi-values.\n"
            "If unknown, keep empty string but never omit fields.\n\n"
            f"ingredient_hint: {ingredient_hint}\n"
            f"annex_hint: {annex_hint}\n"
            f"entry_hint: {entry_hint}\n"
            f"legal_excerpt: {legal_text}\n"
        )
        payload = {"model": model, "input": prompt}
        req = urllib.request.Request(
            "https://api.openai.com/v1/responses",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as response:
                body = json.loads(response.read().decode("utf-8"))
        except urllib.error.URLError as exc:
            raise RuntimeError(f"OpenAI request failed: {exc}") from exc

        text = self._extract_response_text(body)
        row = json.loads(text)
        return ExtractionSuggestion(
            backend="openai",
            row={k: str(v) if v is not None else "" for k, v in row.items()},
            notes="OpenAI extraction completed. Validate before commit.",
        )

    @staticmethod
    def _extract_response_text(body: Dict[str, Any]) -> str:
        if isinstance(body.get("output_text"), str) and body["output_text"].strip():
            return body["output_text"].strip()
        output = body.get("output", [])
        for item in output:
            for content in item.get("content", []):
                maybe_text = content.get("text")
                if isinstance(maybe_text, str) and maybe_text.strip():
                    return maybe_text.strip()
        raise RuntimeError("Could not parse text from OpenAI response.")
