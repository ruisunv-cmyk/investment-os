import unittest
import pandas as pd

from app.signals import analyze
from app.report import render_report


class SignalInterpretationTests(unittest.TestCase):
    def make_frame(self, prices):
        return pd.DataFrame({
            "open": prices,
            "high": [p * 1.01 for p in prices],
            "low": [p * 0.99 for p in prices],
            "close": prices,
        })

    def test_signal_contains_beginner_fields(self):
        prices = [100 + i * 0.1 for i in range(100)]
        result = analyze("TEST", self.make_frame(prices))
        self.assertIn("trend_reading", result)
        self.assertIn("rsi_reading", result)
        self.assertIn("macd_reading", result)
        self.assertIn("atr_pct", result)

    def test_flat_price_is_classified_as_around_averages(self):
        result = analyze("FLAT", self.make_frame([100.0] * 100))
        self.assertEqual(result["trend_reading"], "AROUND_AVERAGES")
        self.assertEqual(result["signal"], "NO_CLEAR_SETUP")

    def test_tiny_downtrend_near_both_averages_is_not_bearish_signal(self):
        prices = [100.0 - i * 0.001 for i in range(100)]
        result = analyze("TINY-DOWN", self.make_frame(prices))
        self.assertEqual(result["trend_reading"], "AROUND_AVERAGES")
        self.assertEqual(result["signal"], "NO_CLEAR_SETUP")

    def test_chinese_report_explains_no_setup(self):
        item = {
            "symbol": "SPY", "signal": "NO_CLEAR_SETUP", "price": 100.0,
            "ema20": 99.0, "ema50": 101.0, "trend_reading": "ABOVE_20_BELOW_50",
            "rsi": 51.0, "rsi_reading": "NEUTRAL", "macd_hist": 0.1,
            "macd_reading": "POSITIVE", "atr": 1.0, "atr_pct": 1.0,
        }
        report = render_report([item])
        self.assertIn("没有任何标的同时满足", report)
        self.assertIn("短期相对强一些", report)
        self.assertIn("胜率", report)
        self.assertIn("不是个性化投资建议", report)


if __name__ == "__main__":
    unittest.main()
