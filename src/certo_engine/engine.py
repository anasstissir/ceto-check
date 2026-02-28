from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from .models import Decision, EvaluationResult, ProductQuery


def _norm(text: str) -> str:
    return re.sub(r"[^A-Z0-9]+", "", text.upper())


@dataclass(frozen=True)
class _ResolvedRule:
    rule: Dict[str, Any]
    matched_by: str


class RuleEngine:
    def __init__(self, rules: List[Dict[str, Any]]) -> None:
        self.rules = rules
        self._index: Dict[str, Dict[str, Any]] = {}
        for rule in rules:
            candidates = [rule["ingredient"], *rule.get("aliases", [])]
            for candidate in candidates:
                self._index[_norm(candidate)] = rule

    @classmethod
    def from_json(cls, rules_path: Path) -> "RuleEngine":
        payload = json.loads(rules_path.read_text(encoding="utf-8"))
        if not isinstance(payload, list):
            raise ValueError("rules file must contain a JSON list")
        return cls(payload)

    @classmethod
    def from_default_rules(cls) -> "RuleEngine":
        root = Path(__file__).resolve().parents[2]
        return cls.from_json(root / "data" / "rules.json")

    def _resolve_rule(self, ingredient: str) -> Optional[_ResolvedRule]:
        normalized = _norm(ingredient)
        rule = self._index.get(normalized)
        if not rule:
            return None
        return _ResolvedRule(rule=rule, matched_by=normalized)

    def evaluate(self, query: ProductQuery) -> EvaluationResult:
        resolved = self._resolve_rule(query.ingredient)
        if not resolved:
            return EvaluationResult(
                decision=Decision.UNKNOWN,
                ingredient_normalized=_norm(query.ingredient),
                rule_id=None,
                summary="No rule found for ingredient in current extracted dataset.",
                reasons=[
                    "The ingredient was not present in the local structured rule set.",
                    "Run extraction on more annex entries to expand coverage.",
                ],
            )

        rule = resolved.rule
        violations: List[str] = []
        obligations: List[str] = []
        reasons: List[str] = []

        for check in rule.get("checks", []):
            kind = check.get("kind")
            message = check.get("message", "")

            if kind == "banned_absolute":
                violations.append(message or "Ingredient is banned.")
                continue

            if kind == "max_concentration_pct":
                max_pct = float(check["value"])
                if query.concentration_pct > max_pct:
                    violations.append(
                        message
                        or (
                            f"Concentration {query.concentration_pct:.4f}% exceeds "
                            f"maximum {max_pct:.4f}%."
                        )
                    )
                else:
                    reasons.append(
                        f"Concentration check passed: {query.concentration_pct:.4f}% <= {max_pct:.4f}%."
                    )
                continue

            if kind == "allowed_only_for_product_categories":
                allowed = set(check.get("values", []))
                if query.product_category not in allowed:
                    violations.append(
                        message
                        or (
                            f"Ingredient only allowed for product categories: "
                            f"{', '.join(sorted(allowed))}."
                        )
                    )
                else:
                    reasons.append(
                        f"Category check passed: {query.product_category} is allowed."
                    )
                continue

            if kind == "forbidden_for_product_categories":
                forbidden = set(check.get("values", []))
                if query.product_category in forbidden:
                    violations.append(
                        message
                        or f"Ingredient not allowed in category: {query.product_category}."
                    )
                continue

            if kind == "forbidden_for_target_populations":
                forbidden = set(check.get("values", []))
                exempt_categories = set(check.get("unless_product_categories", []))
                if query.target_population in forbidden and query.product_category not in exempt_categories:
                    violations.append(
                        message
                        or (
                            f"Ingredient not allowed for target population "
                            f"{query.target_population} in category {query.product_category}."
                        )
                    )
                elif query.target_population in forbidden and query.product_category in exempt_categories:
                    reasons.append(
                        "Population restriction matched, but exempt category is used."
                    )
                continue

            if kind == "label_warning_above_or_equal_pct":
                threshold = float(check["value"])
                if query.concentration_pct >= threshold:
                    obligations.append(message or "Label warning is required.")
                continue

        if violations:
            decision = Decision.NOT_ALLOWED
            summary = "Use is not allowed under the extracted deterministic rule set."
            reasons = violations + reasons
        else:
            if rule.get("status") == "restricted" or obligations:
                decision = Decision.ALLOWED_WITH_CONDITIONS
                summary = "Use is allowed with conditions under the extracted rule set."
            else:
                decision = Decision.ALLOWED
                summary = "Use is allowed under the extracted rule set."

        return EvaluationResult(
            decision=decision,
            ingredient_normalized=resolved.matched_by,
            rule_id=rule.get("rule_id"),
            summary=summary,
            reasons=reasons,
            obligations=obligations,
            citations=rule.get("citations", []),
            debug={
                "input": {
                    "ingredient": query.ingredient,
                    "concentration_pct": query.concentration_pct,
                    "product_category": query.product_category,
                    "target_population": query.target_population,
                },
                "matched_ingredient": rule.get("ingredient"),
            },
        )
