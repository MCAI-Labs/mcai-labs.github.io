"""Read only Bing Webmaster statistics for the public article inventory."""
from collections import Counter
from datetime import datetime, timezone
from http.client import HTTPException
import json
import os
import re
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, build_opener

from search_console import MAP, SITE, NoRedirect, inventory
from seo_report import finish, page_name, record

HOST = "https://ssl.bing.com/webmaster/api.svc/json/"
# The API can return ThrottleHost after a run of closely spaced requests.
URL_QUERY_INTERVAL = 7
ERROR_CODES = {
    1: "InternalError", 2: "UnknownError", 3: "InvalidApiKey",
    4: "ThrottleUser", 5: "ThrottleHost", 6: "UserBlocked", 7: "InvalidUrl",
    8: "InvalidParameter", 9: "TooManySites", 10: "UserNotFound",
    11: "NotFound", 12: "AlreadyExists", 13: "NotAllowed",
    14: "NotAuthorized", 15: "UnexpectedState", 16: "Deprecated",
}


class BingError(RuntimeError):
    """Only locally generated, safe-to-display messages."""


class BingThrottle(BingError):
    """Stop issuing requests when Bing rate-limits the host or account."""


class BingTemporaryFault(BingError):
    """Bing reported an internal or unknown error for an otherwise valid request."""


def classify_http_error(error):
    code = None
    if error.code in (400, 429):
        try:
            response = error.read(4096).decode("utf-8", errors="replace").strip()
            try:
                payload = json.loads(response)
            except json.JSONDecodeError:
                payload = response
            if isinstance(payload, dict):
                payload = payload.get("ErrorCode")
            if isinstance(payload, str):
                payload = payload.removeprefix("ERROR!!!").strip()
                code = next((value for value, name in ERROR_CODES.items()
                             if payload in (str(value), name)), None)
            elif type(payload) is int and payload in ERROR_CODES:
                code = payload
        except (HTTPException, OSError, AttributeError):
            pass
    message = f"HTTP {error.code}"
    if code is not None:
        message += f" · Bing {ERROR_CODES[code]} ({code})"
    if error.code == 429 or code in (4, 5):
        return BingThrottle(message)
    if code in (1, 2):
        return BingTemporaryFault(message)
    return BingError(message)


def query(key, article=None, *, feeds=False):
    if SITE != "https://www.mcai-labs.com/" or (article and not article.startswith(SITE)):
        raise BingError("仅允许生产站点")
    params = {"siteUrl": SITE, "apikey": key}
    method = "GetFeeds" if feeds else "GetCrawlStats"
    if article:
        params["url"] = article
        method = "GetUrlInfo"
    # Bing requires the key in the query. Never log the request or raw errors.
    request = Request(HOST + method + "?" + urlencode(params),
                      headers={"Accept": "application/json"})
    for attempt in range(3):
        try:
            with build_opener(NoRedirect).open(request, timeout=15) as response:
                payload = json.load(response)
            if not isinstance(payload, dict) or "d" not in payload:
                raise BingError("响应格式异常")
            return payload["d"]
        except HTTPError as exc:
            if exc.code not in (500, 502, 503, 504) or attempt == 2:
                fault = classify_http_error(exc)
                if not isinstance(fault, BingTemporaryFault) or attempt > 0:
                    raise fault from None
        except (URLError, HTTPException, OSError):
            if attempt == 2:
                raise BingError("连接失败") from None
        except ValueError:
            raise BingError("无效响应") from None
        time.sleep(URL_QUERY_INTERVAL if article else 2 ** attempt)


def timestamp(value):
    if not value:
        return ""
    match = re.fullmatch(r"/Date\((-?\d+)(?:[+-]\d{4})?\)/", str(value))
    try:
        if match:
            ms = int(match[1])
            if ms <= 0:
                return ""
            dt = datetime.fromtimestamp(ms / 1000, timezone.utc)
        else:
            dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
            if dt.year <= 1970:
                return ""
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M")
    except (ValueError, OverflowError, OSError):
        raise BingError("日期无效") from None


def sitemap_stats(rows):
    if not isinstance(rows, list):
        raise BingError("地图响应格式异常")
    for entry in rows:
        if not isinstance(entry, dict) or entry.get("Url") != MAP:
            continue
        count = entry.get("UrlCount")
        if type(count) is not int or count < 0:
            raise BingError("地图网址数量无效")
        status = entry.get("Status")
        if status != "Success":
            raise BingError("站点地图未返回成功状态")
        return f"[Bing 站点地图]({MAP}) · 已读取 {count} 个网址（不等于收录量）"
    raise BingError("Bing 未返回本站地图")


def site_stats(rows):
    if not isinstance(rows, list):
        raise BingError("全站统计格式异常")
    if not rows:
        return "全站统计暂无数据"
    history = [(timestamp(r.get("Date")), r["InIndex"]) for r in rows
               if isinstance(r, dict) and type(r.get("InIndex")) is int and r["InIndex"] >= 0]
    if not history or not max(history)[0]:
        raise BingError("缺少全站索引统计")
    day, count = max(history)
    return f"Bing 全站已收录 **{count}** 个网址（{day[:10]} UTC，含非文章页面）"


def detail(url, data):
    if data is None:
        return "暂无记录", "—", "—", "—"
    if not isinstance(data, dict) or not {"DiscoveryDate", "LastCrawledDate", "HttpStatus"}.intersection(data):
        raise BingError("缺少网址详情")
    if data.get("Url") and data["Url"] != url:
        raise BingError("返回网址不匹配")
    found = timestamp(data.get("DiscoveryDate"))
    crawled = timestamp(data.get("LastCrawledDate"))
    http = data.get("HttpStatus")
    http = str(http) if type(http) is int and 100 <= http <= 599 else "—"
    status = "已抓取，收录待确认" if crawled else ("已发现，暂无抓取记录" if found else "暂无记录")
    return status, found or "—", crawled or "—", http


def tutorial_dates(dates):
    return {url: stamp for url, stamp in dates.items()
            if re.fullmatch(r"(?:ai-coding/ai|rust-course/rs|embedded-rust/er|open-source-lab/os)"
                            r"-(?:00[1-9]|010)/", url.removeprefix(SITE))}


def page_status(found, crawled, http):
    discovery = "已发现" if found != "—" or crawled != "—" else "暂无记录"
    if crawled == "—":
        return discovery, "暂无抓取记录", "待确认"
    if http.startswith("2"):
        crawl = "抓取成功"
    elif http.startswith(("4", "5")):
        crawl = "抓取失败"
    else:
        crawl = "已抓取"
    return discovery, crawl, "待确认"


def report(dates, key, records=None):
    lines = ["## Bing · 全站收录与文章抓取", ""]
    if not key:
        if records is not None:
            records.extend(record(url, stamp, "未查询", "未查询", "未查询") for url, stamp in dates.items())
        return "\n".join(lines + ["Bing 未配置，未查询。"]), True
    failures = []
    throttled = False
    for label, summarize, feeds in (("地图核对", sitemap_stats, True), ("全站查询", site_stats, False)):
        try:
            lines.append(summarize(query(key, feeds=feeds)))
        except BingError as exc:
            failures.append(f"{label}失败（{exc}）")
            if isinstance(exc, BingThrottle):
                throttled = True
                break
    lines += ["", "暂无记录表示接口未提供数据。GetUrlInfo 缺少单页收录结论，需到 Bing 网址检查确认。",
              "", "|文章|发现|发现时间 UTC|抓取|最近抓取 UTC|HTTP|收录|", "|---|---|---|---|---|---|---|"]
    counts = Counter()
    for index, url in enumerate(dates):
        code = page_name(url)
        status, found, crawled, http = "查询失败", "—", "—", "—"
        discovery = crawl = indexed = status
        if throttled:
            discovery = crawl = indexed = status = "未查询（限流）"
            failures.append(f"{code} 未查询（Bing 已限流，本轮停止）")
        else:
            if index:
                time.sleep(URL_QUERY_INTERVAL)
            try:
                status, found, crawled, http = detail(url, query(key, url))
                discovery, crawl, indexed = page_status(found, crawled, http)
            except BingError as exc:
                failures.append(f"{code} 查询失败（{exc}）")
                throttled = isinstance(exc, BingThrottle)
        counts[status] += 1
        lines.append(f"|[{code}]({url})|{discovery}|{found}|{crawl}|{crawled}|{http}|{indexed}|")
        if records is not None:
            records.append(record(url, dates[url], discovery, crawl, indexed,
                                  discovered_at=None if found == "—" else found,
                                  crawled_at=None if crawled == "—" else crawled,
                                  http=None if http == "—" else int(http)))
    lines += ["", " · ".join(f"{label} {n}" for label, n in counts.items()), "",
              "[在 Bing 网址检查中核实单页收录](https://www.bing.com/webmasters/urlinspection)",
              *failures]
    return "\n".join(lines), bool(failures)


if __name__ == "__main__":
    if SITE != "https://www.mcai-labs.com/" or os.getenv("GITHUB_REF") != "refs/heads/main":
        sys.exit("Production main only")
    dates = inventory(os.getenv("EXPECTED_MAP"), include_news=os.getenv("MONITOR_NEWS") == "true")
    course = os.getenv("BING_COURSE", "").strip().upper()
    if course or os.getenv("BING_TUTORIALS_ONLY") == "true":
        dates = tutorial_dates(dates)
        if course:
            dates = {url: stamp for url, stamp in dates.items() if url.split("/")[-2].upper() == course}
            if len(dates) != 1:
                sys.exit("复验课号必须属于首批 40 篇教程")
        elif len(dates) != 40:
            sys.exit(f"首批教程清单应有 40 篇，当前有 {len(dates)} 篇")
    records = []
    summary, failed = report(dates, os.getenv("BING_WEBMASTER_API_KEY"), records)
    finish("bing", summary, records, failed)
    if failed:
        sys.exit("Bing coverage incomplete")
