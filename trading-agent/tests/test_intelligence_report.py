import unittest
from datetime import date, datetime
from zoneinfo import ZoneInfo

from app.portfolio import HOLDINGS, US_HOLDING_SYMBOLS, NON_US_HOLDINGS, TRADING_CAPITAL_CHF
from app.market_calendar import is_in_scheduled_report_window
from app.report import render_html_report, render_intelligence_report


class PortfolioSpecificationTests(unittest.TestCase):
    def test_six_holdings_are_configured_and_separated_by_market(self):
        self.assertEqual(len(HOLDINGS), 6)
        self.assertEqual(set(US_HOLDING_SYMBOLS), {"HSAI", "TME", "BBAI", "RXRX", "NIO"})
        self.assertEqual(NON_US_HOLDINGS[0]["symbol"], "RR.L")
        self.assertEqual(TRADING_CAPITAL_CHF, 1000.0)

    def test_report_never_invents_rrl_price_or_portfolio_pnl(self):
        report = render_intelligence_report(
            "PRE_MARKET", {}, {}, [], [], [], [], 1000.0
        )
        self.assertIn("RR.L", report)
        self.assertIn("London Stock Exchange data is not connected", report)
        self.assertIn("quantities and cost bases have not been supplied", report)
        self.assertIn("ECONOMIC CALENDAR", report)

    def test_pre_and_post_editions_have_distinct_purpose(self):
        pre = render_intelligence_report("PRE_MARKET", {}, {}, [], [], [], [], 1000.0)
        post = render_intelligence_report("POST_MARKET", {}, {}, [], [], [], [], 1000.0)
        self.assertIn("PRE-MARKET INTELLIGENCE", pre)
        self.assertIn("POST-MARKET INTELLIGENCE", post)
        self.assertIn("DAILY FINANCIAL EDUCATION", post)
        self.assertIn("NEXT SESSION OUTLOOK", post)

    def test_html_email_contains_premium_header_and_source_links(self):
        plain = "PERSONAL INVESTMENT INTELLIGENCE\nPRE-MARKET INTELLIGENCE | 22 Dec 2026\nGenerated time\nGLOBAL MARKETS. YOUR PORTFOLIO. BETTER DECISIONS.\n\nGLOBAL NEWS\n[HIGH] China | Macro\nHEADLINE: Example\nREAD SOURCE: https://example.com/news"
        html = render_html_report(plain, "PRE_MARKET")
        self.assertIn("PERSONAL INVESTMENT INTELLIGENCE", html)
        self.assertIn('href="https://example.com/news"', html)
        self.assertIn("PRE-MARKET INTELLIGENCE", html)


class ScheduleWindowTests(unittest.TestCase):
    def test_pre_market_window(self):
        now = datetime(2026, 12, 22, 8, 0, tzinfo=ZoneInfo("America/New_York"))
        allowed, _ = is_in_scheduled_report_window("PRE_MARKET", now)
        self.assertTrue(allowed)

    def test_regular_post_market_window(self):
        now = datetime(2026, 12, 22, 16, 30, tzinfo=ZoneInfo("America/New_York"))
        allowed, _ = is_in_scheduled_report_window("POST_MARKET", now)
        self.assertTrue(allowed)

    def test_early_close_post_market_window(self):
        now = datetime(2026, 11, 27, 13, 45, tzinfo=ZoneInfo("America/New_York"))
        allowed, _ = is_in_scheduled_report_window("POST_MARKET", now)
        self.assertTrue(allowed)


if __name__ == "__main__":
    unittest.main()
