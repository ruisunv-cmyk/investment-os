import base64
import gzip
from pathlib import Path
import unittest


class ChineseVisualPreviewTests(unittest.TestCase):
    def test_preview_contains_both_chinese_emails_and_is_valid_html(self):
        path = Path(__file__).resolve().parents[1] / "email-templates" / "chinese-visual-preview.html.gz.b64"
        html = gzip.decompress(base64.b64decode(path.read_text(encoding="utf-8"))).decode("utf-8")
        self.assertIn("<!doctype html>", html.lower())
        self.assertIn("第一封：美股盘前全球投资情报", html)
        self.assertIn("第二封：美股盘后全球投资研究报告", html)
        self.assertIn("PERSONAL INVESTMENT INTELLIGENCE", html)
        self.assertIn("单次测试邮件", html)
        self.assertIn("GLOBAL MARKETS. YOUR PORTFOLIO. BETTER DECISIONS.", html)


if __name__ == "__main__":
    unittest.main()
