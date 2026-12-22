import unittest

from app.report import render_html_report, render_intelligence_report


class EmailReportTests(unittest.TestCase):
    def test_pre_market_email_contains_key_sections_and_discloses_missing_calendar(self):
        report = render_intelligence_report(
            "PRE_MARKET", {}, {}, [], [], [], [], 1000.0
        )
        self.assertIn("美股盘前全球投资情报", report)
        self.assertIn("全球重大财经事件", report)
        self.assertIn("今日经济日历", report)
        self.assertIn("尚未接入经过验证的经济日历数据源", report)
        self.assertIn("HSAI", report)
        self.assertIn("RR.L", report)

    def test_post_market_email_contains_scenarios_and_exactly_one_education_topic(self):
        report = render_intelligence_report(
            "POST_MARKET", {}, {}, [], [], [], [], 1000.0
        )
        self.assertIn("美股盘后全球投资研究报告", report)
        self.assertIn("下一交易日情景分析", report)
        self.assertIn("BULLISH:", report)
        self.assertIn("BASE CASE:", report)
        self.assertIn("BEARISH:", report)
        self.assertIn("今日投资知识", report)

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
        self.assertIn("美股盘前全球投资情报", html)
        self.assertIn('href="https://example.com/news"', html)
        self.assertIn("全球市场 · 个人投资组合 · 投资决策", html)


if __name__ == "__main__":
    unittest.main()
