"""Check the deployed sitemap and report Google index coverage for articles."""
from collections import Counter
from datetime import datetime
import hashlib
import json
import os
import re
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import HTTPRedirectHandler, Request, build_opener
import xml.etree.ElementTree as ET

from indexnow import BASE, MANIFEST, read_live
from reading import TRACKS

SITE = BASE
MAP = BASE + "sitemap.xml"
PROPERTY = "https://www.googleapis.com/webmasters/v3/sites/" + quote(SITE, safe="")
SITEMAPS = PROPERTY + "/sitemaps/" + quote(MAP, safe="")
INSPECT = "https://searchconsole.googleapis.com/v1/urlInspection/index:inspect"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def api(token, url, method, body=None):
    request = Request(url, method=method, headers={
        "Authorization": "Bearer " + token, "Content-Type": "application/json"},
        data=json.dumps(body).encode() if body else None)
    for attempt in range(3):
        try:
            with build_opener(NoRedirect).open(request, timeout=20) as response:
                return json.loads(response.read() or b"{}")
        except HTTPError as exc:
            if exc.code not in (429, 500, 502, 503, 504) or attempt == 2:
                raise RuntimeError(f"Google HTTP {exc.code}") from None
        except (URLError, TimeoutError):
            if attempt == 2:
                raise RuntimeError("Google 网络请求失败") from None
        time.sleep(2 ** attempt)


def inventory(expected):
    xml = read_live(MAP)
    if expected and hashlib.sha256(xml.encode()).hexdigest() != expected:
        raise ValueError("线上站点地图与本次构建不一致")
    nodes = ET.fromstring(xml)
    pattern = re.escape(BASE) + "(" + "|".join(TRACKS) + ")/[a-z]+-[0-9]+/"
    sitemap_dates = {node.findtext("{*}loc", ""): node.findtext("{*}lastmod") for node in nodes}
    monitored = {url: stamp for url, stamp in sitemap_dates.items()
                 if url == BASE + "story/" or re.fullmatch(pattern, url)}
    manifest = json.loads(read_live(BASE + MANIFEST))
    published = manifest.get("lastmod", {})
    if (not monitored or set(published) != set(manifest["articles"])
            or not monitored.keys() <= published.keys()
            or any(not stamp or sitemap_dates.get(url) != stamp for url, stamp in published.items())):
        raise ValueError("文章清单与站点地图不一致")
    # Validate every published article, including news. Inspect only the course
    # and story URLs covered by the existing Google and Bing reports.
    for stamp in published.values():
        datetime.fromisoformat(stamp)
    return monitored


def classify(result):
    verdict = result.get("verdict")
    if verdict == "PASS":
        return "已收录"
    if verdict in ("FAIL", "NEUTRAL"):
        return "未收录"
    return "待确认"


def report(dates, token, submit):
    lines = ["## 沐宸AI · Google 收录监控", "", f"[站点地图]({MAP}) · {len(dates)} 篇文章"]
    errors = []
    if not token:
        lines.append("⚠️ 未授权，未提交地图，未查询 Google 收录状态。")
    elif submit:
        try:
            api(token, SITEMAPS, "PUT")
            lines.append("Google 已接受站点地图提交。")
        except RuntimeError as exc:
            errors.append(f"地图提交失败，{exc}")
    if token:
        try:
            info = api(token, SITEMAPS, "GET")
            if info.get("path") != MAP:
                raise RuntimeError("Google 返回的地图地址不匹配")
            lines.append(f"地图待处理 {bool(info.get('isPending'))} · 错误 {int(info.get('errors', 0))}"
                         f" · 警告 {int(info.get('warnings', 0))}")
            if int(info.get("errors", 0)):
                errors.append("Google 报告站点地图错误")
        except RuntimeError as exc:
            errors.append(f"地图回读失败，{exc}")
    lines += ["", "|文章|lastmod|Google 状态|覆盖情况|上次抓取|", "|---|---|---|---|---|"]
    counts = Counter()
    for url, stamp in sorted(dates.items()):
        result = {}
        status = "未查询"
        if token:
            try:
                data = api(token, INSPECT, "POST",
                           {"inspectionUrl": url, "siteUrl": SITE, "languageCode": "zh-CN"})
                result = data.get("inspectionResult", {}).get("indexStatusResult", {})
                if not result:
                    raise RuntimeError("Google 未返回索引状态")
                status = classify(result)
            except RuntimeError as exc:
                errors.append(f"{url} 查询失败，{exc}")
                status = "查询失败"
        counts[status] += 1
        code = url.split("/")[-2].upper()
        reason = re.sub(r"[^\w ，。()（）-]", "", result.get("coverageState", ""))[:90] or "—"
        crawl = re.sub(r"[^0-9T:Z.-]", "", result.get("lastCrawlTime", ""))[:20] or "—"
        lines.append(f"|[{code}]({url})|{stamp}|{status}|{reason}|{crawl}|")
    lines += ["", " · ".join(f"{label} {n}" for label, n in counts.items()), *errors]
    if counts["未收录"]:
        print(f'::warning::{counts["未收录"]} 篇文章尚未收录，详见运行摘要')
    return "\n".join(lines), bool(errors)


def main():
    if BASE != "https://www.mcai-labs.com/" or os.environ.get("GITHUB_REF") != "refs/heads/main":
        sys.exit("Production main only")
    for attempt in range(5):
        try:
            dates = inventory(os.getenv("EXPECTED_MAP"))
            break
        except (ValueError, ET.ParseError, URLError, TimeoutError):
            if attempt == 4:
                raise
            time.sleep(10)
    token = os.environ.get("GSC_TOKEN")
    summary, failed = report(dates, token, os.getenv("SUBMIT") == "true")
    print(summary)
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as output:
        print(summary, file=output)
    if not token:
        print("::warning::Google Search Console 未授权，仅完成线上站点地图校验")
    if failed or (not token and os.getenv("CONFIGURED") == "true"):
        sys.exit("Search Console checks incomplete")


if __name__ == "__main__":
    main()
