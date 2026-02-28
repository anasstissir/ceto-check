from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class Decision(str, Enum):
    ALLOWED = "allowed"
    ALLOWED_WITH_CONDITIONS = "allowed_with_conditions"
    NOT_ALLOWED = "not_allowed"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class ProductQuery:
    ingredient: str
    concentration_pct: float
    product_category: str
    target_population: str = "general"


@dataclass
class EvaluationResult:
    decision: Decision
    ingredient_normalized: str
    rule_id: Optional[str]
    summary: str
    reasons: List[str] = field(default_factory=list)
    obligations: List[str] = field(default_factory=list)
    citations: List[str] = field(default_factory=list)
    debug: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        payload = asdict(self)
        payload["decision"] = self.decision.value
        return payload
