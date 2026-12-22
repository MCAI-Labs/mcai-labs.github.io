"""Prepare a Pages manifest and notify Bing only after live verification."""
from datetime import date, datetime, timezone
import xml.etree.ElementTree as ET
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from reading import TRACKS
from site_url import site_url

BASE = site_url()
MANIFEST = "indexnow.json"
ENDPOINT = "https://www.bing.com/indexnow"


def fingerprint(html):
    # Exclude navigation, repository-wide revision links and progress controls.
    parts = []
    for pattern in (
        r'<h1>.*?</h1>', r'<meta property="og:description"[^>]*>',
        r'<meta property="og:image"[^>]*>', r'<article>.*?</article>'):
        match = re.search(pattern, html, re.S)
        if not match:
            raise ValueError('Missing article metadata or body')
        parts.append(match[0])
    return hashlib.sha256("\n".join(parts).encode()).hexdigest()


def articles(root):
    result = {}
    for track in TRACKS:
        for page in sorted((root / track).glob("*/index.html")):
            if not re.fullmatch(r"[a-z]+-[0-9]+", page.parent.name):
                continue
            url = BASE + page.parent.relative_to(root).as_posix() + "/"
            html = page.read_text()
            if f'<link rel="canonical" href="{url}">' not in html:
                raise ValueError(f"Unexpected canonical for {url}")
            result[url] = fingerprint(html)
    if not result:
        raise ValueError("Empty article list")
    for page in sorted((root / "ai-news").glob("*/*/index.html")):
        url = BASE + page.parent.relative_to(root).as_posix() + "/"
        html = page.read_text()
        if f'<link rel="canonical" href="{url}">' not in html:
            raise ValueError(f"Unexpected canonical for {url}")
        result[url] = fingerprint(html)
    story = root / "story/index.html"
    if story.is_file():
        url = BASE + "story/"
        html = story.read_text()
        if f'<link rel="canonical" href="{url}">' not in html:
            raise ValueError("Unexpected story canonical")
        result[url] = fingerprint(html)
    return result


def read_live(url):
    with urlopen(Request(url, headers={"Cache-Control": "no-cache"}), timeout=15) as response:
        if response.url != url or response.status != 200:
            raise ValueError("Unexpected live response")
        return response.read().decode()


def update_sitemap(root, current, previous, changed):
    ns = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
    ET.register_namespace("", ns[1:-1])
    path = root / "sitemap.xml"
    tree = ET.parse(path)
    nodes = {node.findtext(ns + "loc"): node for node in tree.getroot()}
    dates = {}
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    for url in current:
        stamp = previous.get("lastmod", {}).get(url)
        if url in changed:
            stamp = now
        elif not stamp:
            # Seed pre-existing articles from published metadata, not rebuild time.
            html = (root / url.removeprefix(BASE) / "index.html").read_text()
            match = re.search(r'"datePublished"\s*:\s*"(\d{4}-\d{2}-\d{2})"', html)
            if not match:
                raise ValueError(f"Missing publication date for {url}")
            stamp = date.fromisoformat(match[1]).isoformat()
        datetime.fromisoformat(stamp)
        node = nodes[url]
        mod = node.find(ns + "lastmod")
        if mod is None:
            mod = ET.Element(ns + "lastmod")
            node.insert(1, mod)
        mod.text = dates[url] = stamp
    tree.write(path, encoding="utf-8", xml_declaration=True)
    return dates


def prepare(root):
    try:
        previous = json.loads(read_live(BASE + MANIFEST))
    except HTTPError as error:
        if error.code != 404:
            raise
        previous = {"key": secrets.token_hex(16), "articles": {}}
    key = previous["key"]
    if not re.fullmatch("[a-f0-9]{32}", key):
        raise ValueError("Invalid public verification file name")
    current = articles(root)
    changed = {url: digest for url, digest in current.items()
               if previous["articles"].get(url) != digest}
    dates = update_sitemap(root, current, previous, changed)
    (root / f"{key}.txt").write_text(key)
    digest = hashlib.sha256((root / "sitemap.xml").read_bytes()).hexdigest()
    (root / MANIFEST).write_text(json.dumps({"key": key, "articles": current, "lastmod": dates,
                                             "sitemap": digest}))
    with open(os.environ["GITHUB_OUTPUT"], "a") as output:
        print("sitemap=" + digest, file=output)
        print("submit=" + str(previous.get("sitemap") != digest).lower(), file=output)
        print("changes=" + json.dumps(changed), file=output)
    print(f"IndexNow: {len(changed)} of {len(current)} articles changed")


def submit(changes):
    if not changes:
        print("No article changes. Skipping IndexNow.")
        return
    for attempt in range(6):
        try:
            live = json.loads(read_live(BASE + MANIFEST))
            key = live["key"]
            if not re.fullmatch("[a-f0-9]{32}", key):
                raise ValueError("Invalid public verification file name")
            location = BASE + key + ".txt"
            if read_live(location) != key:
                raise ValueError("Verification file not ready")
            for url, digest in changes.items():
                if not url.startswith(BASE) or live["articles"].get(url) != digest:
                    raise ValueError("Manifest mismatch")
                if fingerprint(read_live(url)) != digest:
                    raise ValueError("Live article mismatch")
            break
        except (URLError, TimeoutError, ValueError, TypeError, KeyError):
            if attempt == 5:
                raise RuntimeError("Live IndexNow checks failed") from None
            time.sleep(10)
    body = dict(host=BASE.split("/")[2], key=key, keyLocation=location, urlList=list(changes))
    request = Request(ENDPOINT, data=json.dumps(body).encode(),
                      headers={"Content-Type": "application/json; charset=utf-8"})
    with urlopen(request, timeout=30) as response:
        if response.url != ENDPOINT or response.status not in (200, 202):
            raise RuntimeError("Unexpected IndexNow response")
        status = "accepted" if response.status == 200 else "verification pending"
        print(f"Bing IndexNow HTTP {response.status} ({status})", *changes, sep="\n")


if __name__ == "__main__":
    if BASE != "https://www.mcai-labs.com/" or os.environ.get("GITHUB_REF") != "refs/heads/main":
        sys.exit("IndexNow is restricted to production main")
    if sys.argv[1:] == ["prepare"]:
        prepare(Path("public"))
    elif sys.argv[1:] == ["submit"]:
        submit(json.loads(os.environ["CHANGES"]))
    else:
        sys.exit("Expected prepare or submit")
