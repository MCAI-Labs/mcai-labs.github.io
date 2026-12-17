"""Verify the rendered artifact, including links that only exist after Zola runs."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit, unquote
import xml.etree.ElementTree as ET

root = Path("public")
site = "https://mcai-labs.github.io/"
pages = {}
links = []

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
                if target.netloc == "mcai-labs.github.io":
                    links.append((self.url, unquote(target.path), unquote(target.fragment)))

for file in root.rglob("index.html"):
    path = "/" + file.relative_to(root).as_posix().removesuffix("index.html")
    page = Page(urljoin(site, path))
    html = file.read_text()
    page.feed(html)
    assert page.canonical == page.url, (page.url, page.canonical)
    pages[path] = page.ids
    if path.count("/") == 3:
        assert "English summary" in html and "<table" in html and "<summary" in html and "FAQ" in html, path
for url, path, anchor in links:
    assert path in pages or (root / path.lstrip("/")).is_file(), (url, path)
    if anchor and path in pages:
        assert anchor in pages[path], (url, path, anchor)
urls = {e.text for e in ET.parse(root / "sitemap.xml").iter() if e.tag.endswith("}loc")}
assert len(pages) >= 14
assert all(urljoin(site, path) in urls for path in pages)
print(f"Verified {len(pages)} pages, {len(links)} internal links and sitemap.")
