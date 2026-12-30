"""Private Bing Webmaster daily traffic and weekly top-query statistics."""
from datetime import datetime, timedelta, timezone
from http.client import HTTPException
import json
import math
import re
import time
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, build_opener

from bing_coverage import BingError, BingTemporaryFault, HOST, classify_http_error
from search_console import NoRedirect, SITE

TRAFFIC = "GetRankAndTrafficStats"
QUERIES = "GetQueryStats"
MAX_BYTES = 16 * 1024 * 1024


def _read(method, key):
    # The required key is in the URL. Never follow a redirect or log the request.
    if method not in (TRAFFIC, QUERIES) or SITE != "https://www.mcai-labs.com/" or not key:
        raise BingError("Bing 只读查询配置无效")
    url = HOST + method + "?" + urlencode({"siteUrl": SITE, "apikey": key})
    req = Request(url, method="GET", headers={"Accept": "application/json"})
    for attempt in range(3):
        try:
            with build_opener(NoRedirect).open(req, timeout=15) as response:
                data = response.read(MAX_BYTES + 1)
            if len(data) > MAX_BYTES:
                raise BingError("Bing 统计响应超出限制")
            payload = json.loads(data)
            if not isinstance(payload, dict) or not isinstance(payload.get("d"), list):
                raise BingError("Bing 统计结构无效")
            return payload["d"]
        except HTTPError as exc:
            error = classify_http_error(exc)
            retry = exc.code in (500, 502, 503, 504) or isinstance(error, BingTemporaryFault)
            if not retry or attempt == 2:
                raise error from None
        except (HTTPException, OSError):
            if attempt == 2:
                raise BingError("Bing 统计连接失败") from None
        except (ValueError, RecursionError):
            raise BingError("Bing 统计响应无效") from None
        time.sleep(2 ** attempt)


def _date(row):
    """Keep Bing's calendar label, including the offset in a WCF date."""
    value = row.get("Date") if isinstance(row, dict) else None
    if isinstance(value, str):
        try:
            m = re.fullmatch(r"/Date\((\d+)(?:([+-])(\d\d)([0-5]\d))?\)/", value)
            if m:
                offset = timedelta(hours=int(m[3] or 0), minutes=int(m[4] or 0))
                zone = timezone(-offset if m[2] == "-" else offset)
                return datetime.fromtimestamp(int(m[1]) // 1000, zone).date()
            return datetime.fromisoformat(value.replace("Z", "+00:00")).date()
        except (ValueError, OSError, OverflowError):
            pass
    raise BingError("Bing 统计日期无效")


def _counts(row):
    values = row.get("Impressions"), row.get("Clicks")
    if any(type(n) is not int or n < 0 for n in values):
        raise BingError("Bing 展示或点击数无效")
    return values


def _top_queries(rows, today, notes):
    # Microsoft documents weekly updates but does not define which end of
    # the week Date represents. Keep the newest batch label without extrapolating.
    batches = [(_date(row), row) for row in rows]
    latest = max((d for d, _ in batches if d <= today), default=None)
    if latest is None:
        notes.append("Bing 暂未返回热门搜索词。")
        return [], None
    results = {}
    for day, row in batches:
        if day != latest:
            continue
        query = row.get("Query")
        if not isinstance(query, str) or not query.strip() or not query.isprintable():
            raise BingError("Bing 词条格式无效")
        impressions, clicks = _counts(row)
        rank = row.get("AvgImpressionPosition")
        if rank is not None and (type(rank) not in (int, float) or not math.isfinite(rank)):
            raise BingError("Bing 搜索词位置无效")
        position = rank if impressions and rank and rank > 0 else None
        if query in results:
            raise BingError("Bing 同批词条重复")
        results[query] = dict(query=query, impressions=impressions, clicks=clicks, position=position)
    notes.append("热门词按周更新，日期为最新批次标签。排名为平均展示位置。")
    ordered = sorted(results.values(), key=lambda r: (-r["impressions"], -r["clicks"], r["query"]))
    if len(ordered) > 100:
        notes.append("仅显示该批次展示量最高的 100 个搜索词。")
    return ordered[:100], str(latest)


def collect(key, today):
    """Read the latest seven dated site traffic rows and the separate keyword batch."""
    days = {}
    for row in _read(TRAFFIC, key):
        day = _date(row)
        if day >= today:
            continue
        if day in days:
            raise BingError("Bing 全站日期重复")
        days[day] = _counts(row)
    end = max(days, default=today - timedelta(days=1))
    start = end - timedelta(days=6)
    series = [counts for day, counts in days.items() if day >= start]
    notes = ["全站汇总包含 Bing 多种搜索渠道，接口未提供全站平均排名。"]
    queries, stamp = _top_queries(_read(QUERIES, key), today, notes)
    status = "ok"
    impressions = clicks = None
    if series:
        impressions, clicks = map(sum, zip(*series))
        if len(series) < 7:
            status = "partial"
            notes.append(f"全站七天内仅有 {len(series)} 天记录，仅汇总已返回日期。")
    else:
        status = "partial" if queries else "empty"
        notes.append("全站暂无已结束日期的记录，窗口内数量待确认。")
    return dict(start=str(start), end=str(end), impressions=impressions, clicks=clicks,
                position=None, queries=queries, query_start=stamp, query_end=stamp,
                notes=notes, status=status)
