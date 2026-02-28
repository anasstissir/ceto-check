from pathlib import Path
import unittest

from certo_engine.engine import RuleEngine
from certo_engine.models import Decision, ProductQuery


class RuleEngineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        root = Path(__file__).resolve().parents[1]
        cls.engine = RuleEngine.from_json(root / "data" / "rules.json")

    def test_phenoxyethanol_under_limit(self) -> None:
        result = self.engine.evaluate(
            ProductQuery(
                ingredient="Phenoxyethanol",
                concentration_pct=0.8,
                product_category="leave_on",
                target_population="general",
            )
        )
        self.assertEqual(result.decision, Decision.ALLOWED_WITH_CONDITIONS)

    def test_phenoxyethanol_above_limit(self) -> None:
        result = self.engine.evaluate(
            ProductQuery(
                ingredient="Phenoxyethanol",
                concentration_pct=1.2,
                product_category="leave_on",
                target_population="general",
            )
        )
        self.assertEqual(result.decision, Decision.NOT_ALLOWED)
        self.assertTrue(any("exceeds" in reason.lower() for reason in result.reasons))

    def test_mit_not_allowed_in_leave_on(self) -> None:
        result = self.engine.evaluate(
            ProductQuery(
                ingredient="Methylisothiazolinone",
                concentration_pct=0.001,
                product_category="leave_on",
                target_population="general",
            )
        )
        self.assertEqual(result.decision, Decision.NOT_ALLOWED)

    def test_mit_allowed_in_rinse_off(self) -> None:
        result = self.engine.evaluate(
            ProductQuery(
                ingredient="Methylisothiazolinone",
                concentration_pct=0.001,
                product_category="rinse_off",
                target_population="general",
            )
        )
        self.assertEqual(result.decision, Decision.ALLOWED_WITH_CONDITIONS)

    def test_banned_ingredient(self) -> None:
        result = self.engine.evaluate(
            ProductQuery(
                ingredient="Chloroform",
                concentration_pct=0.0001,
                product_category="rinse_off",
                target_population="general",
            )
        )
        self.assertEqual(result.decision, Decision.NOT_ALLOWED)

    def test_population_exception_case(self) -> None:
        denied = self.engine.evaluate(
            ProductQuery(
                ingredient="Salicylic Acid",
                concentration_pct=0.3,
                product_category="leave_on",
                target_population="children_under_3",
            )
        )
        allowed = self.engine.evaluate(
            ProductQuery(
                ingredient="Salicylic Acid",
                concentration_pct=0.3,
                product_category="shampoo",
                target_population="children_under_3",
            )
        )
        self.assertEqual(denied.decision, Decision.NOT_ALLOWED)
        self.assertEqual(allowed.decision, Decision.ALLOWED_WITH_CONDITIONS)

    def test_label_obligation(self) -> None:
        result = self.engine.evaluate(
            ProductQuery(
                ingredient="Formaldehyde",
                concentration_pct=0.1,
                product_category="nail_hardener",
                target_population="general",
            )
        )
        self.assertEqual(result.decision, Decision.ALLOWED_WITH_CONDITIONS)
        self.assertTrue(any("label warning" in item.lower() for item in result.obligations))

    def test_unknown_ingredient(self) -> None:
        result = self.engine.evaluate(
            ProductQuery(
                ingredient="Unknownium",
                concentration_pct=0.1,
                product_category="leave_on",
                target_population="general",
            )
        )
        self.assertEqual(result.decision, Decision.UNKNOWN)


if __name__ == "__main__":
    unittest.main()
