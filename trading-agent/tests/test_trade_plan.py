import unittest

from app.trade_plan import build_trade_plans


class TradePlanTests(unittest.TestCase):
    def test_high_risk_news_blocks_symbol(self):
        signals = [{
            "symbol": "ABC",
            "signal": "BULLISH_SETUP",
            "atr": 2.0,
            "last_high": 50.0,
            "setup_score": 10.0,
        }]
        news = [{"symbols": ["ABC"], "risk_level": "HIGH"}]
        plans = build_trade_plans(signals, news, 10.0, 250.0)
        self.assertEqual(plans, [])

    def test_plan_stays_within_daily_risk_budget(self):
        signals = [
            {"symbol": "AAA", "signal": "BULLISH_SETUP", "atr": 2.0, "last_high": 50.0, "setup_score": 5.0},
            {"symbol": "BBB", "signal": "BULLISH_SETUP", "atr": 2.0, "last_high": 55.0, "setup_score": 4.0},
        ]
        plans = build_trade_plans(signals, [], 10.0, 250.0, max_positions=2)
        self.assertLessEqual(sum(float(p["estimated_risk"]) for p in plans), 10.0)

    def test_bearish_signal_does_not_create_short_plan(self):
        signals = [{"symbol": "XYZ", "signal": "BEARISH_SETUP", "atr": 2.0, "last_high": 50.0}]
        self.assertEqual(build_trade_plans(signals, [], 10.0, 250.0), [])


if __name__ == "__main__":
    unittest.main()
