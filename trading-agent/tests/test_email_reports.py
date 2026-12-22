import unittest

from app.report import render_html_report, render_report


class EmailReportTests(unittest.TestCase):
    def test_pre_market_text_discloses_data_limit(self):
        report = render_report([], report_mode="PRE_MARKET")
        self.assertIn("盘前简报", report)
        self.assertIn("不包含实时盘前报价", report)
        self.assertIn("最近18小时", report)

    def test_post_market_text_has_post_close_label(self):
        report = render_report([], report_mode="POST_MARKET")
        self.assertIn("盘后简报", report)
        self.assertIn("最近一个已完成交易日", report)

    def test_html_email_has_sections_badges_and_clickable_links(self):
        plain = (
            "美国市场每日投资简报｜盘前简报\n"
            "生成时间：2026-12-22 14:00（瑞士时间）\n"
            "\n"
            "【先看结论】\n"
            "今天没有任何标的同时满足模型设定的偏多或偏空条件。\n"
            "\n"
            "【过去24小时新闻】\n"
            "NVDA｜高风险关键词｜偏负面｜Company headline\n"
            "原文：https://example.com/news"
        )
        html = render_html_report(plain, report_mode="PRE_MARKET")
        self.assertIn("<!doctype html>", html)
        self.assertIn("盘前 · 开盘前45分钟", html)
        self.assertIn('href="https://example.com/news"', html)
        self.assertIn("高风险关键词", html)
        self.assertIn("Advisory only", html)


if __name__ == "__main__":
    unittest.main()
