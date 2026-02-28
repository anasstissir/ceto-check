import unittest

from certo_engine.ai_assistant import AIExtractionAssistant


class AIExtractionAssistantTests(unittest.TestCase):
    def setUp(self) -> None:
        self.assistant = AIExtractionAssistant(backend="heuristic")

    def test_detects_banned_rule(self) -> None:
        suggestion = self.assistant.suggest_row(
            legal_text="Substance is listed in Annex II and shall not be used in cosmetic products.",
            ingredient_hint="Chloroform",
            annex_hint="II",
            entry_hint="1389",
        )
        self.assertEqual(suggestion.row["status"], "banned")

    def test_detects_max_pct_and_rinse_off(self) -> None:
        suggestion = self.assistant.suggest_row(
            legal_text="Allowed up to 0.0015% and only in rinse-off products.",
            ingredient_hint="Methylisothiazolinone",
            annex_hint="V",
            entry_hint="57",
        )
        self.assertEqual(suggestion.row["max_concentration_pct"], "0.0015")
        self.assertEqual(suggestion.row["allowed_only_categories"], "rinse_off")

    def test_detects_children_exception(self) -> None:
        suggestion = self.assistant.suggest_row(
            legal_text="Not allowed for children under 3 years except shampoo applications.",
            ingredient_hint="Salicylic Acid",
            annex_hint="III",
            entry_hint="98",
        )
        self.assertEqual(suggestion.row["forbidden_populations"], "children_under_3")
        self.assertEqual(
            suggestion.row["forbidden_populations_unless_categories"], "shampoo"
        )


if __name__ == "__main__":
    unittest.main()
