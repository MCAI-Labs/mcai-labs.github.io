"""Isolated Bing reporting tests. No webmaster credentials or network access."""
from datetime import date, timedelta
from io import BytesIO
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit

import bing_performance as bing


TODAY = date(2026, 12, 30)


def traffic(i, n=10, clicks=1):
    return dict(Date=str(TODAY - timedelta(days=i)), Impressions=n, Clicks=clicks)


def keyword(i, query, n=3, position=8):
    return dict(traffic(i, n), Query=query, AvgClickPosition=1, AvgImpressionPosition=position)


def snapshot(daily, weekly):
    with patch.object(bing, "_read", side_effect=[daily, weekly]):
        return bing.collect("test", TODAY)


class BingPerformanceTests(unittest.TestCase):
    def test_independent_windows_and_no_site_rank_inference(self):
        data = snapshot([traffic(i) for i in (5, 3, 4, 7, 6, 9, 10, 8, 0)],
                        [keyword(12, "previous", 999), keyword(5, "second"),
                         keyword(5, "first", 12, 3.5)])
        self.assertEqual((data["start"], data["end"]), ("2026-12-21", "2026-12-27"))
        self.assertEqual((data["impressions"], data["clicks"]), (70, 7))
        self.assertIsNone(data["position"])
        self.assertEqual(data["query_start"], data["query_end"])
        self.assertEqual(data["query_end"], "2026-12-25")
        self.assertEqual([q["query"] for q in data["queries"]], ["first", "second"])
        self.assertEqual(data["queries"][0]["position"], 3.5)
        self.assertEqual(data["status"], "ok")

    def test_no_rows_is_unknown_not_zero(self):
        data = snapshot([], [])
        self.assertEqual(data["status"], "empty")
        for field in ("impressions", "clicks", "position", "query_start", "query_end"):
            self.assertIsNone(data[field])
        zeros = snapshot([traffic(i, 0, 0) for i in range(1, 8)], [])
        self.assertEqual((zeros["status"], zeros["impressions"], zeros["clicks"]), ("ok", 0, 0))

    def test_partial_date_coverage_and_no_substitution_from_queries(self):
        data = snapshot([traffic(1), traffic(7)], [])
        self.assertEqual(data["status"], "partial")
        self.assertEqual(data["impressions"], 20)
        self.assertIn("2 天", "".join(data["notes"]))
        query_only = snapshot([], [keyword(4, "demo", 8, 0)])
        self.assertIsNone(query_only["impressions"])
        self.assertIsNone(query_only["queries"][0]["position"])

    def test_maximum_100_selected_by_impressions(self):
        rows = [keyword(3, str(i), i) for i in range(1, 106)]
        data = snapshot([], rows)
        self.assertEqual([q["impressions"] for q in data["queries"]], list(range(105, 5, -1)))

    def test_date_labels_honor_offsets(self):
        self.assertEqual(bing._date({"Date": "/Date(1316156400000-0700)/"}), date(2011, 9, 16))
        self.assertEqual(bing._date({"Date": "/Date(1704067200000-0800)/"}), date(2023, 12, 31))
        self.assertEqual(bing._date({"Date": "2026-12-26T00:00:00+08:00"}), date(2026, 12, 26))

    def test_reject_malformed_or_ambiguous_data(self):
        for days, terms in [
            ([traffic(1), traffic(1)], []), ([traffic(1, -2)], []),
            ([traffic(1, True)], []), ([{"Date": "invalid"}], []),
            ([], [keyword(2, "test"), keyword(2, "test")]),
            ([], [keyword(2, "test", 3, float("nan"))]),
        ]:
            with self.assertRaises(bing.BingError):
                snapshot(days, terms)

    @patch.object(bing, "build_opener")
    def test_only_two_get_methods_on_expected_site(self, opener):
        opener.return_value.open.return_value.__enter__.return_value.read.return_value = b'{"d":[]}'
        bing.collect("test", TODAY)
        self.assertEqual(opener.return_value.open.call_count, 2)
        for call, method in zip(opener.return_value.open.call_args_list, [bing.TRAFFIC, bing.QUERIES]):
            req = call.args[0]
            parts = urlsplit(req.full_url)
            self.assertEqual(req.get_method(), "GET")
            self.assertEqual(parts.netloc, "ssl.bing.com")
            self.assertEqual(parts.path, "/webmaster/api.svc/json/" + method)
            self.assertEqual(parse_qs(parts.query)["siteUrl"], ["https://www.mcai-labs.com/"])
        opener.assert_called_with(bing.NoRedirect)
        with self.assertRaises(bing.BingError):
            bing._read("Other", "test")
        with self.assertRaises(bing.BingError):
            bing.collect("", TODAY)
        self.assertEqual(opener.return_value.open.call_count, 2)

    @patch.object(bing.time, "sleep")
    @patch.object(bing, "build_opener")
    def test_no_echo_or_retry_for_throttle(self, opener, sleep):
        opener.return_value.open.side_effect = HTTPError(
            "confidential", 400, "confidential", {}, BytesIO(b'{"ErrorCode":5,"Message":"confidential"}'))
        with self.assertRaisesRegex(bing.BingError, r"^HTTP 400 · Bing ThrottleHost \(5\)$"):
            bing.collect("confidential", TODAY)
        self.assertEqual(opener.return_value.open.call_count, 1)
        sleep.assert_not_called()

    @patch.object(bing.time, "sleep")
    @patch.object(bing, "build_opener")
    def test_limited_retries_for_temporary_failure(self, opener, sleep):
        opener.return_value.open.side_effect = OSError("confidential")
        with self.assertRaisesRegex(bing.BingError, r"^Bing 统计连接失败$"):
            bing.collect("confidential", TODAY)
        self.assertEqual(opener.return_value.open.call_count, 3)
        self.assertEqual(sleep.call_count, 2)
