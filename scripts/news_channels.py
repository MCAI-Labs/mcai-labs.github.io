"""Serve each edition at a distinct path for each publishing channel."""

import re


CHANNELS = ("wechat", "douyin")
EDITION_PATH = re.compile(r"/ai-news/\d{4}-\d{2}-\d{2}/(?:morning|noon|evening)/")
ROBOTS = '<meta name="robots" content="noindex, follow">'


def edition_path(path):
    base, _, channel = path.rstrip("/").rpartition("/")
    base += "/"
    if channel in CHANNELS and EDITION_PATH.fullmatch(base):
        return base


def channel_html(html):
    return html.replace("</head>", ROBOTS + "</head>", 1)


def build_channels(root, canonical_pages):
    for article in canonical_pages:
        path = "/" + article.parent.relative_to(root).as_posix() + "/"
        if not EDITION_PATH.fullmatch(path):
            continue
        html = channel_html(article.read_text())
        for channel in CHANNELS:
            directory = article.parent / channel
            directory.mkdir(exist_ok=True)
            (directory / "index.html").write_text(html)
