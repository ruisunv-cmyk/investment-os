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

    def test_complete_run_returns_risk_metrics_and_benchmark(self):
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
        self.assertIn("benchmark_return_pct", result)
        self.assertIn("max_drawdown_pct", result)
        self.assertGreaterEqual(result["max_drawdown_pct"], 0)
        self.assertEqual(result["bar_count"], 130)

    def test_large_price_discontinuity_blocks_backtest(self):
        close = [10.0] * 80
        close[70] = 25.0
        frame = pd.DataFrame({
            "open": close,
            "high": [p * 1.01 for p in close],
            "low": [p * 0.99 for p in close],
            "close": close,
        })
        result = run_backtest(frame)
        self.assertEqual(result["status"], "DATA_QUALITY_WARNING")


if __name__ == "__main__":
    unittest.main()
