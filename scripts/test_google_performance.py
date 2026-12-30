"""Offline Search Analytics fixtures only."""
from datetime import date
import unittest
from unittest.mock import patch

import google_performance as gp


TODAY = date(2026, 12, 30)
PROBE = {"metadata": {"first_incomplete_date": "2026-12-28"}}
TOTAL = {"responseAggregationType": "byProperty",
         "rows": [{"clicks": 7.0, "impressions": 112.0, "position": 8.17}]}


def terms(*names):
    return {"rows": [dict(keys=[q], clicks=0, impressions=i+1, position=3.4)
                     for i, q in enumerate(names)]}


@patch.object(gp, "api")
class Performance(unittest.TestCase):
    def test_property_totals_and_queries_use_same_final_period(self, read):
        read.side_effect = [PROBE, TOTAL, terms("first", "second")]
        data = gp.collect("test", TODAY)
        self.assertEqual(data["status"], "ok")
        self.assertEqual((data["start"], data["end"]), ("2026-12-21", "2026-12-27"))
        self.assertEqual((data["impressions"], data["clicks"], data["position"]), (112, 7, 8.17))
        self.assertEqual([row["query"] for row in data["queries"]], ["second", "first"])
        self.assertEqual(data["queries"][0]["position"], 3.4)
        self.assertIn("匿名", "".join(data["notes"]))
        self.assertEqual(read.call_count, 3)
        for call in read.call_args_list:
            self.assertEqual(call.args[1:3], ("https://www.googleapis.com/webmasters/v3/sites/"
                                            "https%3A%2F%2Fwww.mcai-labs.com%2F/searchAnalytics/query", "POST"))
            self.assertEqual(call.args[3]["aggregationType"], "byProperty")
            self.assertEqual(call.args[3]["type"], "web")
        probe, totals, queries = [call.args[3] for call in read.call_args_list]
        self.assertEqual((probe["dimensions"], probe["dataState"]), (["date"], "all"))
        self.assertEqual(totals["dimensions"], [])
        self.assertEqual(queries["dimensions"], ["query"])
        for body in (totals, queries):
            self.assertEqual(body["dataState"], "final")
            self.assertEqual(body["startDate"], data["query_start"])
            self.assertEqual(body["endDate"], data["query_end"])

    def test_sparse_dates_do_not_move_reporting_window_back(self, read):
        read.side_effect = [{"rows": [{"keys": ["2026-12-16"]}]}, {}, {}]
        data = gp.collect("test", TODAY)
        self.assertEqual((data["end"], data["status"]), ("2026-12-27", "empty"))
        self.assertIsNone(data["impressions"])
        self.assertIsNone(data["clicks"])
        self.assertIsNone(data["position"])
        self.assertFalse(data["queries"])

    def test_camelcase_metadata_across_year_boundary(self, read):
        read.side_effect = [{"metadata": {"firstIncompleteDate": "2027-01-02"}}, TOTAL, {}]
        data = gp.collect("test", date(2027, 1, 3))
        self.assertEqual((data["start"], data["end"]), ("2026-12-26", "2027-01-01"))
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["clicks"], 7)
        self.assertFalse(data["queries"])

    def test_real_zero_has_no_position(self, read):
        read.side_effect = [PROBE, {"rows": [dict(clicks=0, impressions=0, position=0)]}, {}]
        data = gp.collect("test", TODAY)
        self.assertEqual(data["clicks"], 0)
        self.assertEqual(data["impressions"], 0)
        self.assertIsNone(data["position"])

    def test_maximum_100_ordered_by_impressions(self, read):
        read.side_effect = [PROBE, TOTAL, terms(*(str(i) for i in range(105)))]
        data = gp.collect("test", TODAY)
        self.assertEqual(len(data["queries"]), 100)
        self.assertEqual(data["queries"][0]["query"], "104")

    def test_bad_query_keeps_verified_totals_only(self, read):
        for detail in (ValueError("private"), terms("private", "private"), terms("private\n"),
                       {"rows": [{"keys": ["private"], "clicks": 1, "impressions": 0}]}):
            read.side_effect = [PROBE, TOTAL, detail]
            data = gp.collect("test", TODAY)
            self.assertEqual(data["status"], "partial")
            self.assertEqual(data["impressions"], 112)
            self.assertFalse(data["queries"])
            self.assertNotIn("private", str(data))
            self.assertIsNone(data["query_end"])

    def test_invalid_aggregates_fail_closed_without_payload(self, read):
        for result in (RuntimeError("sensitive"), {"error": "sensitive"}, {"rows": ["sensitive"]},
                       {"responseAggregationType": "byPage"}, {"rows": [{}, {}]},
                       {"rows": [dict(clicks=0, impressions=True)]},
                       {"rows": [dict(clicks=-1, impressions=10)]},
                       {"rows": [dict(clicks=0, impressions=1.4)]},
                       {"rows": [dict(clicks=0, impressions=5, position=float("inf"))]}):
            read.side_effect = [PROBE, result]
            with self.assertRaisesRegex(RuntimeError, "^Google 搜索效果汇总读取或校验失败$"):
                gp.collect("test", TODAY)

    def test_no_calls_without_auth_or_for_other_sites(self, read):
        with self.assertRaises(RuntimeError):
            gp.collect("", TODAY)
        with patch.object(gp, "SITE", "https://preview.example.org/"), self.assertRaises(RuntimeError):
            gp.collect("test", TODAY)
        read.assert_not_called()
