from datetime import date, datetime, timedelta, timezone
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import bing_coverage as bing
import search_console as sc
import seo_report as seo


TODAY = date(2026, 12, 30)
COURSE = seo.BASE + "ai-coding/ai-001/"
STORY = seo.BASE + "story/"


def news(age, phase="morning"):
    return f"{seo.BASE}ai-news/{TODAY - timedelta(days=age)}/{phase}/"


class NewsInventory(unittest.TestCase):
    def test_order_cutoff_and_archive_budget(self):
        urls = {news(age, phase): "2026-12-30" for age in range(28)
                for phase in ("morning", "noon", "evening")}
        urls.update({STORY: "2026-10-02", COURSE: "2026-10-02"})
        expected = [news(age, phase) for age in range(7)
                    for phase in ("evening", "noon", "morning")]
        dates = seo.inspection_dates(urls, True, TODAY)
        self.assertEqual(list(dates)[:23], expected + [COURSE, STORY])
        self.assertEqual(len(dates), 21 + 2 + 6)
        self.assertEqual(len({url.split("/")[-3] for url in list(dates)[23:]}), 2)
        self.assertEqual(list(dates), list(seo.inspection_dates(dict(reversed(urls.items())), True, TODAY)))
        self.assertNotEqual(list(dates)[23:], list(seo.inspection_dates(urls, True, TODAY + timedelta(days=1)))[23:])
        self.assertEqual(list(seo.inspection_dates(urls, False)), [COURSE, STORY])

    def test_only_public_canonical_editions(self):
        today, older = news(0), news(6, "noon")
        urls = [news(-1), today + "wechat/", today + "douyin/", today + "?tracking=1",
                news(0, "midnight"), today.replace("morning/", ""), today.replace("www.", "other."),
                today, older, news(8)]
        dates = seo.inspection_dates(dict.fromkeys(urls, "2025-01-01"), True, TODAY)
        self.assertEqual(list(dates), [today, older, news(8)])
        self.assertEqual(seo.page_name(today), "2026-12-30 早报")
        self.assertEqual(seo.page_name(older), "2026-12-24 午报")
        self.assertEqual(seo.page_name(news(2, "evening")), "2026-12-28 晚报")

    def test_growing_archive_is_covered(self):
        # New issues arrive daily, and must not starve earlier dates.
        visited = set()
        for delta in range(63):
            archive = {news(-i): "2026-12-30" for i in range(delta + 1)}
            today = TODAY + timedelta(days=delta + 7)
            selected = seo.inspection_dates(archive, True, today)
            self.assertLessEqual(len(selected), 2)
            visited.update(selected)
        self.assertEqual(visited, set(archive))

    @patch.object(seo, "datetime", wraps=datetime)
    def test_beijing_midnight(self, clock):
        instant = datetime(2026, 12, 29, 16, 1, tzinfo=timezone.utc)
        clock.now.side_effect = lambda tz: instant.astimezone(tz)
        self.assertEqual(list(seo.inspection_dates({news(0): "2026-12-29"}, True)), [news(0)])


class NewsReports(unittest.TestCase):
    dates = seo.inspection_dates({COURSE: "2026-12-15", news(0): "2026-12-30"}, True, TODAY)

    @patch.object(sc, "api")
    def test_google_read_only_and_failure_isolation(self, api):
        article = {"coverageState": "已发现 - 尚未编入索引", "verdict": "NEUTRAL",
                   "referringUrls": ["private-value"]}
        api.side_effect = [{"path": sc.MAP}, {"inspectionResult": {"indexStatusResult": article}},
                           RuntimeError("Google HTTP 429")]
        records = []
        summary, failed = sc.report(self.dates, "private-token", False, records)
        self.assertTrue(failed)
        self.assertEqual([v.args[2] for v in api.call_args_list], ["GET", "POST", "POST"])
        self.assertEqual([v.args[3]["inspectionUrl"] for v in api.call_args_list[1:]], list(self.dates))
        self.assertIn("2026-12-30 早报", summary)
        self.assertIn("|已发现|未抓取|—|未收录|", summary)
        self.assertIsNone(records[0]["discovered_at"])
        self.assertEqual(records[1]["index"], "查询失败")
        self.assertNotIn("private", json.dumps(records) + summary)

    @patch.object(bing.time, "sleep")
    @patch.object(bing, "query")
    def test_bing_evidence_and_throttle(self, query, sleep):
        feed = [{"Status": "Success", "Url": sc.MAP, "UrlCount": 80}]
        page = {"DiscoveryDate": "2026-12-30T08:44:00+08:00", "LastCrawledDate": "2026-12-30T00:51:00Z",
                "HttpStatus": 200, "IsPage": True, "Url": news(0)}
        query.side_effect = [feed, [], page, None]
        records = []
        summary, failed = bing.report(self.dates, "private", records)
        self.assertFalse(failed)
        self.assertEqual([c.args[1] for c in query.call_args_list[2:]], list(self.dates))
        self.assertEqual(records[0]["discovered_at"], "2026-12-30 00:44")
        self.assertEqual(records[0]["crawl"], "抓取成功")
        self.assertEqual(records[0]["index"], "待确认")
        self.assertIn("2026-12-30 早报", summary)
        self.assertEqual(records[1]["discovery"], "暂无记录")
        self.assertEqual(records[1]["index"], "待确认")
        sleep.assert_called_once_with(7)
        query.side_effect = [feed, [], bing.BingThrottle("HTTP 429")]
        records = []
        _, failed = bing.report(self.dates, "private", records)
        self.assertTrue(failed)
        self.assertEqual([x["index"] for x in records], ["查询失败", "未查询（限流）"])

    def test_daily_snapshot_and_summary(self):
        with tempfile.TemporaryDirectory() as directory:
            report = Path(directory) / "report.json"
            summary = Path(directory) / "summary.md"
            items = [seo.record(news(0), "2026-12-30", "已发现", "抓取成功", "已收录")]
            with patch.dict(os.environ, SEO_SNAPSHOT=str(report), GITHUB_STEP_SUMMARY=str(summary)), \
                    patch("sys.stdout", new=io.StringIO()):
                seo.finish("google", "自测", items, False)
            snapshot = json.loads(report.read_text())
            self.assertEqual(snapshot["pages"], items)
            self.assertEqual(snapshot["engine"], "google")
            self.assertFalse(snapshot["failed"])
            self.assertEqual(summary.read_text().strip(), "自测")
