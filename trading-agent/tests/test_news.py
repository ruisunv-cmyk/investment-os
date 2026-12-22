import unittest

from app.news import score_headline


class NewsScoringTests(unittest.TestCase):
    def test_positive_headline(self):
        result = score_headline("Company beats earnings and raises guidance")
        self.assertEqual(result["sentiment"], "POSITIVE")
        self.assertEqual(result["risk_level"], "NORMAL")

    def test_legal_event_is_high_risk(self):
        result = score_headline("Company faces fraud investigation")
        self.assertEqual(result["risk_level"], "HIGH")
        self.assertIn("fraud", result["risk_terms"])

    def test_neutral_headline(self):
        result = score_headline("Company schedules investor conference")
        self.assertEqual(result["sentiment"], "NEUTRAL")


if __name__ == "__main__":
    unittest.main()
