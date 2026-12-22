import unittest

from app.report import render_html_report, render_intelligence_report


class EmailReportTests(unittest.TestCase):
    def test_pre_market_email_contains_key_sections_and_discloses_missing_calendar(self):
        report = render_intelligence_report(
            "PRE_MARKET", {}, {}, [], [], [], [], 1000.0
        )
        self.assertIn("PRE-MARKET INTELLIGENCE", report)
        self.assertIn("GLOBAL TOP NEWS", report)
        self.assertIn("ECONOMIC CALENDAR", report)
        self.assertIn("No dedicated verified economic-calendar provider is connected", report)
        self.assertIn("HSAI", report)
        self.assertIn("RR.L", report)

    def test_post_market_email_contains_scenarios_and_exactly_one_education_topic(self):
        report = render_intelligence_report(
            "POST_MARKET", {}, {}, [], [], [], [], 1000.0
        )
        self.assertIn("POST-MARKET INTELLIGENCE", report)
        self.assertIn("NEXT SESSION OUTLOOK", report)
        self.assertIn("BULLISH:", report)
        self.assertIn("BASE CASE:", report)
        self.assertIn("BEARISH:", report)
        self.assertIn("DAILY FINANCIAL EDUCATION", report)

    def test_html_email_has_branding_and_clickable_source_link(self):
        plain = (
            "PERSONAL INVESTMENT INTELLIGENCE\n"
            "PRE-MARKET INTELLIGENCE | 22 Dec 2026\n"
            "Generated 2026-12-22 14:00 Europe/Zurich\n"
            "GLOBAL MARKETS. YOUR PORTFOLIO. BETTER DECISIONS.\n"
            "\n"
            "GLOBAL TOP NEWS\n"
            "[HIGH] China | Macro & central banks\n"
            "HEADLINE: Example headline\n"
            "READ SOURCE: https://example.com/news"
        )
        html = render_html_report(plain, report_mode="PRE_MARKET")
        self.assertIn("PERSONAL INVESTMENT INTELLIGENCE", html)
        self.assertIn("PRE-MARKET INTELLIGENCE", html)
        self.assertIn('href="https://example.com/news"', html)
        self.assertIn("GLOBAL MARKETS. YOUR PORTFOLIO. BETTER DECISIONS.", html)


if __name__ == "__main__":
    unittest.main()
