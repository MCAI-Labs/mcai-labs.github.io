"""Verify the rendered artifact, including links that only exist after Zola runs."""
import json
import re
from metadata import Metadata, encode
from news_channels import CHANNELS, EDITION_PATH, channel_html, edition_path
from reading import TRACKS
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit, unquote
import xml.etree.ElementTree as ET

root = Path("public")
from site_url import site_url
site = site_url()
pages = {}
channel_pages = set()
links = []
letter = "/open-source-lab/os-000/"

def is_lesson(path):
    return path.count("/") == 3 and path.split("/")[1] in TRACKS and path != letter

class Page(HTMLParser):
    def __init__(self, url):
        super().__init__()
        self.ids = set()
        self.url = url
        self.canonical = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.add(a["id"])
        if a.get("rel") == "canonical":
            self.canonical = a.get("href")
        for key in ("href", "src"):
            if key in a:
                target = urlsplit(urljoin(self.url, a[key]))
                if target.netloc == urlsplit(site).netloc:
                    links.append((self.url, unquote(target.path), unquote(target.fragment)))

for file in root.rglob("index.html"):
    path = "/" + file.relative_to(root).as_posix().removesuffix("index.html")
    page = Page(urljoin(site, path))
    html = file.read_text()
    page.feed(html)
    original = edition_path(path)
    if original:
        assert page.canonical == urljoin(site, original), (path, page.canonical)
        assert Metadata(html).meta["robots"] == "noindex, follow", path
        assert html == channel_html((root / original.strip("/") / "index.html").read_text()), path
        channel_pages.add(path)
        continue
    assert page.canonical == page.url, (page.url, page.canonical)
    pages[path] = page.ids
    if path == letter:
        assert "English summary" in html and "FAQ" in html and "戒指" not in html
        assert 'href="/ai-coding/ai-001/"' in html and html.count("<img ") >= 7
    elif is_lesson(path):
        assert "English summary" in html and "<table" in html and "<summary" in html and "FAQ" in html, path
for url, path, anchor in links:
    assert path in pages or path in channel_pages or (root / path.lstrip("/")).is_file(), (url, path)
    if anchor and path in pages:
        assert anchor in pages[path], (url, path, anchor)
urls = {e.text for e in ET.parse(root / "sitemap.xml").iter() if e.tag.endswith("}loc")}
assert len(pages) >= 14
assert all(urljoin(site, path) in urls for path in pages)
assert channel_pages == {path + channel + "/" for path in pages
                         if EDITION_PATH.fullmatch(path) for channel in CHANNELS}
print(f"Verified {len(pages)} pages, {len(links)} internal links and sitemap.")

# Keep the public discovery files, visible content and citations consistent.

index = (root / "llms.txt").read_text()
revisions = dict(line.split() for line in (root / "revisions.txt").read_text().splitlines())
assert urls == {urljoin(site, path) for path in pages}
assert all(f"]({urljoin(site, path)})" not in index for path in channel_pages)
assert "Sitemap: " + site + "sitemap.xml" in (root / "robots.txt").read_text()
assert Metadata((root / "404.html").read_text()).meta["robots"] == "noindex"
assert "</script>" not in encode([{"headline": "</script>"}])
titles, descriptions = set(), set()
articles = 0
for path in pages:
    html = (root / path.strip("/") / "index.html").read_text()
    data = Metadata(html)
    m = data.meta
    for tag in ("google-site-verification", "msvalidate.01"):
        assert bool(m.get(tag)) == (path == "/"), (path, tag)
    url = urljoin(site, path)
    assert m["og:url"] == url and f"]({url})" in index, url
    assert m["og:title"] and m["og:title"] not in titles, url
    assert m["description"] and m["description"] not in descriptions, url
    titles.add(m["og:title"])
    descriptions.add(m["description"])
    assert m["twitter:card"] == "summary_large_image"
    assert m["og:image"].startswith(site) and (root / m["og:image"][len(site):]).is_file()
    blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
    assert len(blocks) == 1, url
    graph = json.loads(blocks[0])["@graph"]
    nodes = {item["@type"]: item for item in graph}
    assert nodes["WebSite"]["url"] == site and nodes["Organization"]["name"] == "沐宸AI"
    assert any(n["@id"] == url + "#page" and n["description"] == m["description"] for n in graph)
    if path != "/":
        crumbs = nodes["BreadcrumbList"]["itemListElement"]
        assert crumbs[-1]["item"] == url and all(c["item"] in urls for c in crumbs), url
    if path == "/story/":
        story = nodes["Article"]
        assert len(crumbs) == 2 and story["headline"] == m["citation_title"]
        assert story["about"]["@id"] == nodes["Organization"]["@id"]
        assert story["author"]["@id"] == nodes["Person"]["@id"]
        assert story["image"] == m["og:image"] and m["description"] == m["og:description"]
    if path == letter:
        article = nodes["Article"]
        assert len(crumbs) == 3 and crumbs[1]["item"] == site + "open-source-lab/"
        assert article["headline"] == m["citation_title"] and article["datePublished"] == "2026-12-18"
        assert article["author"]["@id"] == nodes["Person"]["@id"] and article["image"] == m["og:image"]
        assert "cite" in pages[path] and "isBasedOn" not in article
    elif is_lesson(path):
        articles += 1
        article = nodes["Article"]
        repo = path.split("/")[1]
        sha = revisions[repo]
        assert len(crumbs) == 3 and crumbs[1]["item"] == site + repo + "/"
        assert article["headline"] == m["citation_title"] and nodes["Person"]["name"] == m["author"]
        assert article["version"] == sha and re.fullmatch("[0-9a-f]{40}", sha)
        assert article["isBasedOn"] == data.snapshot and data.snapshot in index
        assert data.snapshot.startswith(f"https://github.com/MCAI-Labs/{repo}/tree/{sha}/")
        assert "cite" in pages[path] and article["license"] in html
    elif path.startswith("/ai-news/") and m.get("og:type") == "article":
        article = nodes["Article"]
        assert len(crumbs) == 4 and crumbs[1]["item"] == site + "ai-news/"
        assert article["articleSection"] == "AI 快讯"
        assert article["datePublished"] == path.split("/")[2]
print(f"Verified {len(pages)} JSON-LD graphs, {articles} pinned articles, social previews and llms.txt.")

from reading import lesson_order
lessons = sorted((p for p in pages if is_lesson(p)), key=lambda p: lesson_order(Path(p) / "index.html"))
docs = json.loads((root / "search.json").read_text())
assert len(docs) == len(pages) and {d["path"] for d in docs} == set(pages)
assert all(d["title"] and d["text"] for d in docs)
assert {d["path"] for d in docs if d["lesson"]} == set(lessons)
feed = ET.parse(root / "rss.xml").getroot()
items = feed.findall("channel/item")
articles = [*lessons, letter]
assert feed.findtext("channel/link") == site and len(items) == len(articles)
assert {i.findtext("link") for i in items} == {urljoin(site,p) for p in articles}
assert len({i.findtext("guid") for i in items}) == len(items)
for i, path in enumerate(lessons):
    html = (root / path.strip("/") / "index.html").read_text()
    assert 'type="application/rss+xml"' in html and site + "rss.xml" in html
    for rel, j in [("prev",i-1), ("next",i+1)]:
        actual = re.findall(f'<a rel="{rel}" href="([^"]+)"', html)
        assert actual == ([lessons[j]] if 0 <= j < len(lessons) else []), path
print(f"Verified {len(docs)} search documents, {len(items)} RSS items and adjacent links.")

catalog = json.loads((root / "lessons.json").read_text())
assert {item["url"] for item in catalog.values()} == set(lessons)
assert {"ai-001","rs-001","er-001","os-001"} <= pages["/labs/"]
assert (root / "labs.wasm").read_bytes().startswith(b"\x00asm")
assert len(json.loads((root / "projects.json").read_text())) == 4
print("Verified lesson catalog, project data and WASM artifact.")
