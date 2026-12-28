import os
import unittest

os.environ.setdefault(
    "DATABASE_URL",
    "postgresql://test:test@localhost:5432/test",
)

from scraper.client import validate_url
from reports.export import safe_spreadsheet_value


class UrlValidationTests(unittest.TestCase):
    def test_accepts_only_expected_https_host(self):
        validate_url("https://books.toscrape.com/catalogue/page-1.html")
        validate_url("https://books.toscrape.com:443/catalogue/page-1.html")

    def test_rejects_non_https(self):
        with self.assertRaises(ValueError):
            validate_url("http://books.toscrape.com/")

    def test_rejects_lookalike_host(self):
        for url in (
            "https://books.toscrape.com.attacker.example/",
            "https://books.toscrape.com./",
        ):
            with self.subTest(url=url), self.assertRaises(ValueError):
                validate_url(url)

    def test_rejects_other_host_and_port(self):
        with self.assertRaises(ValueError):
            validate_url("https://example.com/")
        with self.assertRaises(ValueError):
            validate_url("https://books.toscrape.com:8443/")

    def test_rejects_userinfo(self):
        for url in (
            "https://user:pass@books.toscrape.com/",
            "https://books.toscrape.com@evil.example/",
        ):
            with self.subTest(url=url), self.assertRaises(ValueError):
                validate_url(url)

    def test_rejects_ambiguous_authorities_and_controls(self):
        for url in (
            "https://books.toscrape.com\\@evil.example/",
            "https://books.toscrape.com\n@evil.example/",
            "https://books.toscrape.com:0443/",
        ):
            with self.subTest(url=url), self.assertRaises(ValueError):
                validate_url(url)


class SpreadsheetSafetyTests(unittest.TestCase):
    def test_formula_prefixes_are_escaped(self):
        for value in ("=1+1", "+SUM(A1:A2)", "-2+3", "@SUM(A1:A2)", "  =1+1"):
            with self.subTest(value=value):
                self.assertTrue(safe_spreadsheet_value(value).startswith("'"))

    def test_normal_text_and_numbers_are_unchanged(self):
        self.assertEqual(safe_spreadsheet_value("A normal title"), "A normal title")
        self.assertEqual(safe_spreadsheet_value(12.5), 12.5)
        self.assertIsNone(safe_spreadsheet_value(None))


if __name__ == "__main__":
    unittest.main()
