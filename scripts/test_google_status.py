import unittest

from google_status import describe


class GoogleStatusTests(unittest.TestCase):
    def test_unknown_and_discovered(self):
        for reason in ("URL is unknown to Google", "Google 无法识别此网址"):
            self.assertEqual(describe({"coverageState": reason, "verdict": "NEUTRAL"}),
                             ("未发现", "暂无抓取记录", "未收录"))
        for reason in ("已发现 - 尚未编入索引", "Discovered - currently not indexed"):
            self.assertEqual(describe({"coverageState": reason, "verdict": "NEUTRAL"}),
                             ("已发现", "未抓取", "未收录"))

    def test_discovery_requires_evidence(self):
        for data in ({"sitemap": ["https://example.org/sitemap.xml"]},
                     {"pageFetchState": "PAGE_FETCH_STATE_UNSPECIFIED"},
                     {"verdict": "VERDICT_UNSPECIFIED"}):
            self.assertEqual(describe(data), ("待确认", "暂无抓取记录", "待确认"))
        self.assertEqual(describe({"verdict": "PASS"}), ("已发现", "暂无抓取记录", "已收录"))

    def test_fetch_is_independent_of_indexing(self):
        self.assertEqual(describe({"pageFetchState": "SUCCESSFUL", "verdict": "NEUTRAL"}),
                         ("已发现", "抓取成功", "未收录"))
        self.assertEqual(describe({"pageFetchState": "NOT_FOUND", "verdict": "FAIL",
                                   "lastCrawlTime": "2026-12-30T00:15:00Z"}),
                         ("已发现", "抓取失败", "未收录"))
        self.assertEqual(describe({"pageFetchState": "BLOCKED_ROBOTS_TXT"})[1], "抓取受阻")
        for data in ({"lastCrawlTime": "2026-12-30T00:15:00Z"},
                     {"coverageState": "已抓取 - 尚未编入索引"},
                     {"coverageState": "Crawled - currently not indexed"}):
            self.assertEqual(describe(data), ("已发现", "已抓取", "待确认"))
