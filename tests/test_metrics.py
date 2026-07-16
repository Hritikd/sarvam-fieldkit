import unittest

from fieldkit.metrics import (
    character_error_rate,
    critical_term_recall,
    numeral_preservation,
    script_distribution,
    word_error_rate,
)


class MetricsTests(unittest.TestCase):
    def test_word_error_rate_counts_one_deletion(self):
        self.assertEqual(word_error_rate("one two three four", "one two four"), 0.25)

    def test_word_error_rate_returns_none_without_reference(self):
        self.assertIsNone(word_error_rate("", "anything"))

    def test_character_error_rate_is_zero_for_equal_text(self):
        self.assertEqual(character_error_rate("ನಮಸ್ಕಾರ", "ನಮಸ್ಕಾರ"), 0.0)

    def test_critical_terms_are_case_insensitive(self):
        recall, missing = critical_term_recall(
            ["Order", "Deliver"], "your order will arrive"
        )
        self.assertEqual(recall, 0.5)
        self.assertEqual(missing, ["Deliver"])

    def test_critical_terms_require_token_boundaries(self):
        recall, missing = critical_term_recall(["order"], "preorder is enabled")
        self.assertEqual(recall, 0.0)
        self.assertEqual(missing, ["order"])

    def test_numeral_preservation_detects_changed_identifier(self):
        recall, missing = numeral_preservation("order 4821", "order 421")
        self.assertEqual(recall, 0.0)
        self.assertEqual(missing, ["4821"])

    def test_numeral_preservation_canonicalizes_kannada_digits(self):
        recall, missing = numeral_preservation("ಆರ್ಡರ್ ೪೮೨೧", "ಆರ್ಡರ್ 4821")
        self.assertEqual(recall, 1.0)
        self.assertEqual(missing, [])

    def test_script_distribution_detects_kannada_and_latin(self):
        distribution = script_distribution("ನನ್ನ order")
        self.assertEqual(set(distribution), {"Kannada", "Latin"})
        self.assertAlmostEqual(sum(distribution.values()), 1.0, places=3)


if __name__ == "__main__":
    unittest.main()
