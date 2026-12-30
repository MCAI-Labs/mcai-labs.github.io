"""Translate URL Inspection evidence into independent, per-page statuses."""
import re


FETCH_ERRORS = {
    "SOFT_404", "NOT_FOUND", "ACCESS_DENIED", "SERVER_ERROR", "REDIRECT_ERROR",
    "ACCESS_FORBIDDEN", "BLOCKED_4XX", "INTERNAL_CRAWL_ERROR", "INVALID_URL",
}


def describe(result):
    """Return discovery, fetch and indexing states without inferring dates."""
    index = {"PASS": "已收录", "FAIL": "未收录", "NEUTRAL": "未收录"}.get(
        result.get("verdict"), "待确认")
    fetch = result.get("pageFetchState")
    coverage = re.sub(r"\s+", "", result.get("coverageState") or "").lower()
    if fetch == "SUCCESSFUL":
        return "已发现", "抓取成功", index
    if fetch == "BLOCKED_ROBOTS_TXT" or result.get("robotsTxtState") == "DISALLOWED":
        return "已发现", "抓取受阻", index
    if fetch in FETCH_ERRORS:
        return "已发现", "抓取失败", index
    if result.get("lastCrawlTime") or coverage.startswith(("已抓取", "crawled-")):
        return "已发现", "已抓取", index
    if index == "已收录":
        return "已发现", "暂无抓取记录", index
    if coverage.startswith(("已发现", "discovered-")):
        return "已发现", "未抓取", index
    if "urlisunknowntogoogle" in coverage or re.search(
            r"google(?:尚未发现|无法识别|还?不知道|尚不知晓|不认识).*(?:网址|url)", coverage):
        return "未发现", "暂无抓取记录", index
    return "待确认", "暂无抓取记录", index
