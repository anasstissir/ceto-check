from __future__ import annotations

import argparse
import json
from pathlib import Path

from .engine import RuleEngine
from .models import ProductQuery


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Evaluate cosmetic ingredient compliance using deterministic extracted rules."
    )
    parser.add_argument("--ingredient", required=True, help="Ingredient name or INCI")
    parser.add_argument(
        "--concentration",
        required=True,
        type=float,
        help="Ingredient concentration in percent (w/w in final product)",
    )
    parser.add_argument(
        "--category",
        default="leave_on",
        help="Product category (e.g., leave_on, rinse_off, shampoo, nail_hardener)",
    )
    parser.add_argument(
        "--population",
        default="general",
        help="Target population (e.g., general, children_under_3)",
    )
    parser.add_argument(
        "--rules",
        default=None,
        help="Path to compiled rules JSON (defaults to data/rules.json)",
    )
    return parser


def main() -> None:
    parser = _build_parser()
    args = parser.parse_args()

    if args.rules:
        engine = RuleEngine.from_json(Path(args.rules).resolve())
    else:
        engine = RuleEngine.from_default_rules()

    result = engine.evaluate(
        ProductQuery(
            ingredient=args.ingredient,
            concentration_pct=args.concentration,
            product_category=args.category,
            target_population=args.population,
        )
    )

    print(json.dumps(result.to_dict(), indent=2))


if __name__ == "__main__":
    main()
