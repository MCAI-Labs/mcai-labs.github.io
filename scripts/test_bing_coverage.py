import io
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
    def test_throttle_is_identified_without_echoing_the_response(self, opener, sleep):
        opener.return_value.open.side_effect = HTTPError(
            "private-key-in-url", 400, "private", {},
            io.BytesIO(b'{"ErrorCode":5,"Message":"private-key-in-body"}'))
        with self.assertRaisesRegex(bing.BingThrottle, r"^HTTP 400 · Bing ThrottleHost \(5\)$"):
            bing.query("private", self.url)
        sleep.assert_not_called()

    @patch.object(bing, "build_opener")
    def test_other_400_and_429_stay_distinct(self, opener):
        opener.return_value.open.side_effect = [
            HTTPError("private", 400, "private", {}, io.BytesIO(b'{"ErrorCode":7}')),
            HTTPError("private", 429, "private", {}, io.BytesIO(b"{}")),
        ]
        with self.assertRaisesRegex(bing.BingError, "InvalidUrl") as failure:
            bing.query("private", self.url)
        self.assertNotIsInstance(failure.exception, bing.BingThrottle)
        with self.assertRaisesRegex(bing.BingThrottle, "HTTP 429"):
            bing.query("private", self.url)

    @patch.object(bing.time, "sleep")
    @patch.object(bing, "build_opener")
    def test_unknown_error_retried_once(self, opener, sleep):
        def vendor_error():
            return HTTPError("private", 400, "private", {}, io.BytesIO(b'{"ErrorCode":2}'))

        fake_response = opener.return_value.open.return_value.__enter__.return_value
        fake_response.read.return_value = b'{"d":{"DiscoveryDate":null}}'
        opener.return_value.open.side_effect = [vendor_error(), opener.return_value.open.return_value]
        self.assertEqual(bing.query("private", self.url), {"DiscoveryDate": None})
        sleep.assert_called_once_with(bing.URL_QUERY_INTERVAL)

        sleep.reset_mock()
        opener.return_value.open.side_effect = [vendor_error(), vendor_error()]
        with self.assertRaisesRegex(bing.BingTemporaryFault, "UnknownError"):
            bing.query("private", self.url)
        sleep.assert_called_once_with(bing.URL_QUERY_INTERVAL)

    @patch.object(bing.time, "sleep")
    @patch.object(bing, "query")
    def test_pace_and_stop_when_throttled(self, query, sleep):
        dates = {bing.SITE + f"ai-coding/ai-{number:03d}/": "2026-12-17"
                 for number in (1, 2, 3)}
        query.side_effect = [
            [{"Url": bing.MAP, "UrlCount": 40, "Status": "Success"}],
            [], None, bing.BingThrottle("HTTP 400 · Bing ThrottleHost (5)"),
        ]
        body, failed = bing.report(dates, "test")
        self.assertTrue(failed)
        self.assertIn("AI-002 查询失败（HTTP 400 · Bing ThrottleHost (5)）", body)
        self.assertIn("AI-003 未查询", body)
        self.assertEqual(query.call_count, 4)
        sleep.assert_called_once_with(bing.URL_QUERY_INTERVAL)

    def test_tutorial_inventory_excludes_editorial_and_future_pages(self):
        extras = {bing.SITE + part: "2026-12-22"
                  for part in ("story/", "ai-news/2026-12-22/morning/",
                               "open-source-lab/os-000/", "ai-coding/ai-011/")}
        self.assertEqual(bing.tutorial_dates({**self.dates, **extras}), self.dates)
