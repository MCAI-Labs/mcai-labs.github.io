from hashlib import sha256
from datetime import date
import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

import search_console as sc


class Coverage(unittest.TestCase):
    url = sc.BASE + "ai-coding/ai-001/"
    dates = {url: "2026-12-17"}

    @patch.object(sc, "read_live")
    def test_live_version(self, read):
        xml = f"<urlset><url><loc>{self.url}</loc><lastmod>2026-12-17</lastmod></url></urlset>"
        read.side_effect = [xml, json.dumps({"articles": self.dates, "lastmod": self.dates}), xml]
        self.assertEqual(sc.inventory(sha256(xml.encode()).hexdigest()), self.dates)
        with self.assertRaises(ValueError):
            sc.inventory("stale")

    @patch.object(sc, "read_live")
    def test_story_in_inventory(self, read):
        dates = {**self.dates, sc.BASE + "story/": "2026-12-18"}
        entries = "".join(f"<url><loc>{u}</loc><lastmod>{d}</lastmod></url>" for u, d in dates.items())
        read.side_effect = [f"<urlset>{entries}</urlset>", json.dumps({"articles": dates, "lastmod": dates})]
        self.assertEqual(sc.inventory(None), dates)

    @patch.object(sc, "read_live")
    def test_daily_news_and_unchanged_release_scope(self, read):
        news = sc.BASE + "ai-news/2026-12-22/morning/"
        dates = {**self.dates, news: "2026-12-22"}
        entries = "".join(f"<url><loc>{u}</loc><lastmod>{d}</lastmod></url>" for u, d in dates.items())
        xml = f"<urlset>{entries}</urlset>"
        good = json.dumps({"articles": dates, "lastmod": dates})
        stale = json.dumps({"articles": dates, "lastmod": {**dates, news: "2026-12-21"}})
        read.side_effect = [xml, good, xml, good, xml, stale, xml, stale]
        self.assertEqual(list(sc.inventory(None, today=date(2026, 12, 22))), [news, self.url])
        self.assertEqual(sc.inventory(None, include_news=False), self.dates)
        with self.assertRaisesRegex(ValueError, "文章清单与站点地图不一致"):
            sc.inventory(None, include_news=False)
        with self.assertRaisesRegex(ValueError, "文章清单与站点地图不一致"):
            sc.inventory(None, today=date(2026, 12, 22))

    @patch.object(sc, "api")
    def test_missing_auth(self, api):
        summary, _ = sc.report(self.dates, None, True)
        api.assert_not_called()
        self.assertIn("未查询", summary)
        self.assertNotIn("未收录", summary)

    @patch.object(sc, "api")
    def test_submit_read_inspect(self, api):
        api.side_effect = [{}, {"path": sc.MAP, "errors": "0"},
                           {"inspectionResult": {"indexStatusResult": {"verdict": "PASS"}}}]
        summary, failed = sc.report(self.dates, "test", True)
        self.assertFalse(failed)
        self.assertEqual([c.args[2] for c in api.call_args_list], ["PUT", "GET", "POST"])
        self.assertIn("https%3A%2F%2Fwww.mcai-labs.com%2F/sitemaps/", api.call_args_list[0].args[1])
        self.assertEqual(api.call_args.args[3]["inspectionUrl"], self.url)
        self.assertEqual(api.call_args.args[3]["siteUrl"], "https://www.mcai-labs.com/")
        self.assertIn("已收录 1", summary)

    @patch.object(sc, "api")
    def test_daily_and_errors(self, api):
        api.side_effect = [{"path": sc.MAP}, RuntimeError("Google HTTP 403")]
        summary, failed = sc.report(self.dates, "test", False)
        self.assertTrue(failed)
        self.assertEqual([c.args[2] for c in api.call_args_list], ["GET", "POST"])
        self.assertIn("查询失败", summary)
        self.assertEqual(sc.classify({"verdict": "NEUTRAL"}), "未收录")
        self.assertEqual(sc.classify({}), "待确认")

    @patch.object(sc.time, "sleep")
    @patch.object(sc, "build_opener")
    def test_quota_retry_limit(self, opener, sleep):
        opener.return_value.open.side_effect = HTTPError(sc.INSPECT, 429, "quota", {}, None)
        with self.assertRaisesRegex(RuntimeError, "429"):
            sc.api("test", sc.INSPECT, "POST", {"siteUrl": sc.SITE})
        self.assertEqual(sleep.call_count, 2)

    @patch.object(sc, "build_opener")
    def test_invalid_response_is_redacted(self, opener):
        response = opener.return_value.open.return_value.__enter__.return_value
        response.read.return_value = b"private invalid response"
        with self.assertRaisesRegex(RuntimeError, "^Google 响应格式异常$"):
            sc.api("test", sc.INSPECT, "POST", {"siteUrl": sc.SITE})
