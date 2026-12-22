import unittest
import pandas as pd

from app.signals import analyze


class TechnicalSignalTests(unittest.TestCase):
    def frame(self, prices):
        return pd.DataFrame({
            "open": prices,
            "high": [p * 1.01 for p in prices],
            "low": [p * 0.99 for p in prices],
            "close": prices,
        })

    def test_200_day_average_is_available_with_long_history(self):
        result = analyze("TEST", self.frame([100 + i * 0.1 for i in range(260)]))
        self.assertIsNotNone(result["ema200"])

    def test_200_day_average_is_unavailable_with_short_history(self):
        result = analyze("TEST", self.frame([100 + i * 0.1 for i in range(100)]))
        self.assertIsNone(result["ema200"])

    def test_flat_price_is_neutral(self):
        result = analyze("FLAT", self.frame([100.0] * 100))
        self.assertEqual(result["trend_reading"], "AROUND_AVERAGES")
        self.assertEqual(result["signal"], "NO_CLEAR_SETUP")


if __name__ == "__main__":
    unittest.main()
