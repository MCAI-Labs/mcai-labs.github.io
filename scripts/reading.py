"""Build reading links, search text and RSS from the rendered HTML."""
import json
from html import escape
from html.parser import HTMLParser
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET

TRACKS = ("ai-coding", "rust-course", "embedded-rust", "open-source-lab")


class Body(HTMLParser):
    def __init__(self, html, scope):
        super().__init__()
        self.scope = scope
        self.active = False
        self.parts = []
        self.feed(html)
        self.text = " ".join(" ".join(self.parts).split())

    def handle_starttag(self, tag, attrs):
        if tag == self.scope:
            self.active = True

    def handle_endtag(self, tag):
        if tag == self.scope:
            self.active = False

    def handle_data(self, data):
        if self.active:
            self.parts.append(data)


def lesson_order(path):
    return TRACKS.index(path.parent.parent.name), int(path.parent.name.split("-")[1])


def navigation(lessons, pages):
    result = {}
    for i, path in enumerate(lessons):
        cards = []
        for j, rel, label in [(i-1, "prev", "← 上一篇"), (i+1, "next", "下一篇 →")]:
            if not 0 <= j < len(lessons):
                continue
            target = lessons[j]
            meta = pages[target].meta
            track = pages[target.parent.parent / "index.html"].meta["og:title"].split(" | ")[0]
            href = urlsplit(meta["og:url"]).path
            title = meta["og:title"].removesuffix(" | 沐宸AI")
            cards.append(f'<a rel="{rel}" href="{escape(href)}"><span>{label} · {escape(track)}</span>'
                         f'<strong>{escape(title)}</strong></a>')
        result[path] = '<div class="pager" role="navigation" aria-label="继续阅读">' + "".join(cards) + "</div>"
    return result


def build_reading(root, pages):
    home = pages[root / "index.html"].meta
    lessons = sorted((p for p, data in pages.items() if data.snapshot), key=lesson_order)
    docs = []
    for path, data in pages.items():
        meta = data.meta
        body = Body(path.read_text(), "article" if data.snapshot else "main")
        docs.append(dict(path=urlsplit(meta["og:url"]).path, title=meta["og:title"].removesuffix(" | 沐宸AI"),
                         text=body.text, lesson=bool(data.snapshot)))
    (root / "search.json").write_text(json.dumps(docs, ensure_ascii=False, separators=(",", ":")))

    rss = ET.Element("rss", version="2.0")
    channel = ET.SubElement(rss, "channel")
    ET.SubElement(channel, "title").text = "沐宸AI · 实验教程"
    ET.SubElement(channel, "link").text = home["og:url"]
    ET.SubElement(channel, "description").text = home["description"]
    ET.SubElement(channel, "language").text = "zh-CN"
    ET.register_namespace("atom", "http://www.w3.org/2005/Atom")
    ET.SubElement(channel, "{http://www.w3.org/2005/Atom}link",
                  href=home["og:url"] + "rss.xml", rel="self", type="application/rss+xml")
    articles = [p for p, data in pages.items() if data.meta.get("og:type") == "article" and p != root / "story/index.html"]
    for path in sorted(articles, key=lambda p: (pages[p].meta.get("article:published_time", ""),lesson_order(p)[1]), reverse=True):
        meta = pages[path].meta
        item = ET.SubElement(channel, "item")
        ET.SubElement(item, "title").text = meta["og:title"].removesuffix(" | 沐宸AI")
        ET.SubElement(item, "link").text = meta["og:url"]
        ET.SubElement(item, "guid", isPermaLink="false").text = "MCAI-Labs:" + path.parent.name
        ET.SubElement(item, "description").text = meta["description"]
    ET.ElementTree(rss).write(root / "rss.xml", encoding="utf-8", xml_declaration=True)
    return navigation(lessons, pages)
