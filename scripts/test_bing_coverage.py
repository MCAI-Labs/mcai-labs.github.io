import unittest
from unittest.mock import patch
from urllib.error import HTTPError

import bing_coverage as bing


class BingTests(unittest.TestCase):
    url = bing.SITE + "ai-coding/ai-001/"
    dates = {url: "2026-12-17"}

    def test_crawl_is_not_indexing(self):
        status, discovered, crawl, http = bing.detail(self.url, {
            "Url": self.url, "IsPage": True, "HttpStatus": 200,
            "DiscoveryDate": "/Date(-62135596800000)/",
            "LastCrawledDate": "/Date(1704067200000+0800)/"})
        self.assertEqual((discovered, crawl, http), ("—", "2024-01-01 00:00", "200"))
        self.assertIn("待确认", status)
        self.assertNotIn("已收录", status)

    def test_unknown_or_stale(self):
        self.assertEqual(bing.detail(self.url, None)[0], "暂无记录")
        self.assertIn("已发现", bing.detail(self.url, {"DiscoveryDate": "2026-12-18T01:00:00Z"})[0])
        with self.assertRaises(bing.BingError):
            bing.detail(self.url, {"Url": bing.SITE, "HttpStatus": 200})
        with self.assertRaises(bing.BingError):
            bing.detail(self.url, {"Invalid": True})

    def test_map_not_index_count(self):
        feed = {"Url": bing.MAP, "UrlCount": 18, "Status": "Success"}
        self.assertIn("18 个网址", bing.sitemap_stats([feed]))
        with self.assertRaises(bing.BingError):
            bing.sitemap_stats([dict(feed, Url="https://example.org/sitemap.xml")])
        with self.assertRaises(bing.BingError):
            bing.sitemap_stats([dict(feed, Status="Error")])

    def test_site_latest_zero(self):
        self.assertIn("**0**", bing.site_stats([
            {"InIndex": 0, "Date": "2026-12-18"}, {"InIndex": 10, "Date": "2026-12-10"}]))
        self.assertIn("暂无数据", bing.site_stats([]))

    @patch.object(bing, "query")
    def test_partial_failure(self, query):
        query.side_effect = [[], bing.BingError("HTTP 503"), {"LastCrawledDate": None}]
        body, failed = bing.report(self.dates, "test")
        self.assertTrue(failed)
        self.assertIn("HTTP 503", body)
        self.assertIn("AI-001", body)
        self.assertIn("暂无记录", body)

    @patch.object(bing, "query")
    def test_missing_key(self, query):
        body, failed = bing.report(self.dates, "")
        self.assertTrue(failed)
        self.assertIn("未配置", body)
        query.assert_not_called()

    @patch.object(bing.time, "sleep")
    @patch.object(bing, "build_opener")
    def test_redaction_and_retry(self, opener, sleep):
        opener.return_value.open.side_effect = HTTPError("private", 429, "private", {}, None)
        with self.assertRaises(bing.BingError) as error:
            bing.query("private", self.url)
        self.assertEqual(str(error.exception), "HTTP 429")
        self.assertEqual(sleep.call_count, 2)
