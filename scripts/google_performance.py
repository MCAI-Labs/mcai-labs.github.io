"""Read Google Search Console web performance. Never print responses or search terms."""
from datetime import date, timedelta
import math

from search_console import PROPERTY, SITE, api

ENDPOINT = PROPERTY + "/searchAnalytics/query"
LIMIT = 25_000


def _read(token, start, end, dimensions, state="final"):
    body = {"startDate": str(start), "endDate": str(end), "type": "web",
            "aggregationType": "byProperty", "dataState": state, "dimensions": dimensions}
    if dimensions == ["query"]:
        body["rowLimit"] = LIMIT
    data = api(token, ENDPOINT, "POST", body)
    if (not isinstance(data, dict) or "error" in data
            or data.get("responseAggregationType", "byProperty") != "byProperty"
            or not isinstance(data.get("rows", []), list)):
        raise ValueError("Invalid property response")
    return data


def _window(token, today, notes):
    # The previous Beijing calendar date has started in PT at every possible run time.
    # A sparse property's last impression is not the end of its reporting period.
    latest = today - timedelta(days=1)
    first = latest - timedelta(days=13)
    probe = _read(token, first, latest, ["date"], state="all")
    meta = probe.get("metadata", {})
    boundary = meta.get("first_incomplete_date") or meta.get("firstIncompleteDate")
    if boundary:
        cutoff = date.fromisoformat(boundary)
        if not first <= cutoff <= latest:
            raise ValueError("Invalid finalization boundary")
        end = cutoff - timedelta(days=1)
    else:
        # Some properties return no fresh rows or metadata. Use a bounded recent
        # window and still request only finalized metrics in both reads.
        end = today - timedelta(days=3)
        notes.append("未返回结算边界，查询截至执行日期前三天的七日窗口，仅计已定稿数据。")
    return end - timedelta(days=6), end


def _count(value):
    if type(value) not in (int, float) or not math.isfinite(value) or value < 0 or int(value) != value:
        raise ValueError("Invalid count")
    return int(value)


def _metrics(row):
    clicks = _count(row["clicks"])
    impressions = _count(row["impressions"])
    position = row.get("position")
    if clicks > impressions:
        raise ValueError("Invalid clicks")
    if position is not None:
        if type(position) not in (int, float) or not math.isfinite(position) or position < 0:
            raise ValueError("Invalid position")
        position = float(position) if impressions and position else None
    return dict(impressions=impressions, clicks=clicks, position=position)


def _queries(rows):
    by_query = {}
    for row in rows:
        keys = row["keys"]
        if not isinstance(keys, list) or len(keys) != 1:
            raise ValueError("Invalid grouping")
        term = keys[0]
        if (not isinstance(term, str) or not term.strip() or term in by_query
                or len(term) > 4096 or any(ord(c) < 32 or 0xD800 <= ord(c) <= 0xDFFF for c in term)):
            raise ValueError("Invalid query")
        by_query[term] = dict(query=term, **_metrics(row))
    return sorted(by_query.values(), key=lambda r: (-r["impressions"], -r["clicks"], r["query"]))[:100]


def collect(token, today):
    """Return only site and query metrics for the same seven PT dates. today is a Beijing date."""
    if not token or SITE != "https://www.mcai-labs.com/":
        raise RuntimeError("Google 搜索效果未授权或站点不符")
    notes = ["Google 网页搜索按美国太平洋时间统计。全站汇总包含匿名搜索，明细仅列返回词中展示最多的 100 条。"]
    try:
        start, end = _window(token, today, notes)
        rows = _read(token, start, end, []).get("rows", [])
        if len(rows) > 1 or (rows and rows[0].get("keys")):
            raise ValueError("Invalid totals")
        metrics = _metrics(rows[0]) if rows else dict(clicks=None, impressions=None, position=None)
    except Exception:
        raise RuntimeError("Google 搜索效果汇总读取或校验失败") from None
    report = dict(start=str(start), end=str(end), **metrics, queries=[], query_start=None,
                  query_end=None, notes=notes, status="ok" if rows else "empty")
    if not rows:
        notes.append("本期没有全站汇总记录，缺失值留空。")
    try:
        details = _read(token, start, end, ["query"]).get("rows", [])
        report.update(queries=_queries(details), query_start=str(start), query_end=str(end))
        if details and not rows:
            report["status"] = "partial"
        if len(details) >= LIMIT:
            notes.append("搜索词达到单次查询上限，仅比较本次返回的词。")
    except Exception:
        notes.append("搜索词读取或校验失败，保留独立的全站汇总。")
        report["status"] = "partial"
    return report
