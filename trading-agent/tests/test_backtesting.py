import unittest
import pandas as pd

from app.backtesting import run_backtest


class BacktestTests(unittest.TestCase):
    def test_insufficient_history_is_reported(self):
        frame = pd.DataFrame({
            "open": [10.0] * 20,
            "high": [11.0] * 20,
            "low": [9.0] * 20,
            "close": [10.0] * 20,
        })
        result = run_backtest(frame)
        self.assertEqual(result["status"], "INSUFFICIENT_DATA")
        self.assertEqual(result["trade_count"], 0)

    def test_complete_run_returns_risk_metrics(self):
        index = range(180)
        close = [100 + i * 0.08 + ((i % 9) - 4) * 0.65 for i in index]
        frame = pd.DataFrame({
            "open": [p * 0.999 for p in close],
            "high": [p * 1.012 for p in close],
            "low": [p * 0.988 for p in close],
            "close": close,
        })
        result = run_backtest(frame)
        self.assertEqual(result["status"], "OK")
        self.assertIn("total_return_pct", result)
        self.assertIn("max_drawdown_pct", result)
        self.assertGreaterEqual(result["max_drawdown_pct"], 0)


if __name__ == "__main__":
    unittest.main()
