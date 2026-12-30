"""Shared selection and public, credential-free snapshots for the two SEO jobs."""
from datetime import date, datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
from zoneinfo import ZoneInfo

from indexnow import BASE
from reading import TRACKS

BEIJING = ZoneInfo("Asia/Shanghai")
PHASES = {"morning": "早报", "noon": "午报", "evening": "晚报"}
NEWS = re.compile(re.escape(BASE) + r"ai-news/([0-9]{4}-[0-9]{2}-[0-9]{2})/(" + "|".join(PHASES) + ")/")
LESSON = re.compile(re.escape(BASE) + "(" + "|".join(TRACKS) + ")/[a-z]+-[0-9]+/")


def page_name(url):
    match = NEWS.fullmatch(url)
    if match:
        return f"{match[1]} {PHASES[match[2]]}"
    return url.split("/")[-2].upper()


def inspection_dates(dates, include_news, today=None):
    """Order the two engines identically, independent of sitemap order and lastmod."""
    today = today or datetime.now(BEIJING).date()
    start = today - timedelta(days=6)
    regular, recent, archive = [], [], {}
    for url in dates:
        if url == BASE + "story/" or LESSON.fullmatch(url):
            regular.append(url)
            continue
        match = NEWS.fullmatch(url)
        if not include_news or not match:
            continue
        day = date.fromisoformat(match[1])
        if day > today:
            continue
        entry = (day, tuple(PHASES).index(match[2]), url)
        if day >= start:
            recent.append(entry)
        else:
            archive.setdefault(day, []).append(entry)

    # Walk two archive dates per day. Double the sweep length (1, 2, 4, ...)
    # as the calendar advances so appending a new day cannot skip older dates.
    order = [url for _, _, url in sorted(recent, reverse=True)] + sorted(regular)
    if archive:
        days = sorted(archive)
        age = (start - days[0]).days
        sweep = 1 << (age.bit_length() - 1)
        offset = (2 * (age - sweep)) % len(days)
        for day in (days[offset:] + days[:offset])[:2]:
            order.extend(url for _, _, url in sorted(archive[day], reverse=True))
    return {url: dates[url] for url in order}


def record(url, stamp, discovery, crawl, indexed, *, discovered_at=None, crawled_at=None,
           http=None, coverage=None):
    # Whitelist fields. Never serialize raw inspection responses or requests.
    return {"url": url, "page": page_name(url), "lastmod": stamp,
            "discovery": discovery, "discovered_at": discovered_at,
            "crawl": crawl, "crawled_at": crawled_at, "index": indexed,
            "http": http, "coverage": coverage}


def finish(engine, summary, records, failed):
    print(summary)
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as output:
        print(summary, file=output)
    path = os.getenv("SEO_SNAPSHOT")
    if path:
        data = {"engine": engine, "finished_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "time_zone": "UTC",
                "failed": failed, "pages": records}
        Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
