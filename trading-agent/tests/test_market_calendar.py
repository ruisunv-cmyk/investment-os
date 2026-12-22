import unittest
from datetime import date

from app.market_calendar import is_nyse_trading_day


class MarketCalendarTests(unittest.TestCase):
    def test_christmas_is_not_a_trading_day(self):
        self.assertFalse(is_nyse_trading_day(date(2026, 12, 25)))

    def test_regular_monday_is_a_trading_day(self):
        self.assertTrue(is_nyse_trading_day(date(2026, 12, 28)))


if __name__ == "__main__":
    unittest.main()
