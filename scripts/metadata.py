"""Build linked data and a text index from the same rendered page metadata."""
import json
from html.parser import HTMLParser
from pathlib import Path
from reading import build_reading
from learning import compile_learning
from news_channels import build_channels, edition_path

ROOT = Path("public")


class Metadata(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.meta = {}
        self.snapshot = None
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "meta":
            self.meta[a.get("property", a.get("name"))] = a.get("content")
        if tag == "a" and "data-revision" in a:
            self.snapshot = a["href"]
            self.rev = a["data-revision"]


def encode(graph):
    # Script data is raw text in HTML, even when its type is JSON-LD.
    return json.dumps({"@context": "https://schema.org", "@graph": graph},
                      ensure_ascii=False).replace("<", r"\u003c")


def build():
    pages = {p: Metadata(p.read_text()) for p in sorted(ROOT.rglob("index.html"))
             if not edition_path("/" + p.parent.relative_to(ROOT).as_posix() + "/")}
    compile_learning(ROOT, pages)
    navigation = build_reading(ROOT, pages)
    home = pages[ROOT / "index.html"].meta
    base = home["og:url"]
    org = {"@type": "Organization", "@id": base + "#org", "name": "沐宸AI",
           "alternateName": "MCAI Labs", "url": base, "sameAs": ["https://github.com/MCAI-Labs"]}
    author = {"@type": "Person", "@id": base + "about/#author", "name": "皮哥",
              "url": base + "about/", "sameAs": ["https://github.com/byx-darwin"]}
    site = {"@type": "WebSite", "@id": base + "#site", "name": "沐宸AI", "url": base,
            "inLanguage": "zh-CN", "publisher": {"@id": org["@id"]}}
    lessons, sections = [], []
    courses = {p.parent.parent for p, data in pages.items() if data.snapshot}
    for path, data in pages.items():
        meta = data.meta
        url = meta["og:url"]
        name = meta["og:title"].removesuffix(" | 沐宸AI")
        kind = "CollectionPage" if path.parent in courses else "WebPage"
        if url == base + "about/":
            kind = "AboutPage"
        doc = {"@type": kind, "@id": url + "#page", "url": url, "name": name,
               "description": meta["description"], "inLanguage": "zh-CN",
               "isPartOf": {"@id": site["@id"]}}
        graph = [org, site, doc]
        trail = [("首页", base)]
        if meta.get("og:type") == "article":
            if url == base + "story/":
                label = "品牌故事"
                doc["about"] = {"@id": org["@id"]}
            else:
                course = pages[path.parent.parent / "index.html"].meta
                label = course["og:title"].removesuffix(" | 沐宸AI")
                if path.relative_to(ROOT).parts[0] == "ai-news":
                    label = "AI 快讯"
                    trail.append((label, base + "ai-news/"))
                    trail.append((path.parent.parent.name, course["og:url"]))
                else:
                    trail.append((label, course["og:url"]))
            article = {"@type": "Article", "@id": url + "#article", "url": url,
                       "mainEntityOfPage": {"@id": doc["@id"]}, "articleSection": label,
                       "headline": meta["citation_title"], "description": meta["description"],
                       "inLanguage": "zh-CN", "author": {"@id": author["@id"]},
                       "publisher": {"@id": org["@id"]}, "image": meta["og:image"]}
            if url == base + "story/":
                article["about"] = {"@id": org["@id"]}
                article["version"] = "1.1"
            if data.snapshot:
                article.update(license="https://creativecommons.org/licenses/by/4.0/",
                               version=data.rev, isBasedOn=data.snapshot)
            if "article:published_time" in meta:
                article["datePublished"] = meta["article:published_time"]
            doc["mainEntity"] = {"@id": article["@id"]}
            graph.extend([author, article])
            entry = f"- [{name}]({url}): {meta['description']}"
            if data.snapshot:
                lessons.append(entry + f" [源码快照]({data.snapshot})")
            else:
                sections.append(entry)
        elif url != base:
            if kind == "AboutPage":
                graph.append(author)
                doc["about"] = {"@id": author["@id"]}
            sections.append(f"- [{name}]({url}): {meta['description']}")
        if url != base:
            trail.append((name, url))
            doc["breadcrumb"] = {"@id": url + "#breadcrumb"}
            graph.append({"@type": "BreadcrumbList", "@id": url + "#breadcrumb",
                          "itemListElement": [
                              {"@type": "ListItem", "position": n, "name": title, "item": link}
                              for n, (title, link) in enumerate(trail, 1)]})
        html = path.read_text().replace("<!-- lesson-navigation -->", navigation.get(path, ""))
        block = '<script type="application/ld+json">' + encode(graph) + '</script>'
        path.write_text(html.replace("</head>", block + "</head>", 1))
    lines = ["# 沐宸AI", "", "> " + home["description"], "",
             f"[网站首页]({base}) · [作者与署名]({base}about/) · [教程版本]({base}revisions.txt)",
             "", "## 实验教程", "", *lessons, "", "## 栏目与专题", "", *sections, ""]
    (ROOT / "llms.txt").write_text("\n".join(lines))
    build_channels(ROOT, pages)


if __name__ == "__main__":
    build()
