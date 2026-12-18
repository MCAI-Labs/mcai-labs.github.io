import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

import indexnow as idx


class IndexNowTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.output = self.root / "outputs"
        self.live = {}
        self.url = idx.BASE + "open-source-lab/os-000/"
        self.page = self.root / "open-source-lab/os-000/index.html"
        self.page.parent.mkdir(parents=True)
        self.html = (f'<link rel="canonical" href="{self.url}"><h1>创刊篇</h1>'
                     '<meta property="og:description" content="测试">'
                     '<meta property="og:image" content="cover"><article>内容</article>')
        self.page.write_text(self.html)
        for mock in (patch("sys.stdout"),
                     patch.dict(os.environ, GITHUB_OUTPUT=str(self.output)),
                     patch.object(idx, "read_live", side_effect=self.read),
                     patch.object(idx.time, "sleep")):
            mock.start()
            self.addCleanup(mock.stop)

    def read(self, url):
        if url not in self.live:
            raise HTTPError(url, 404, "missing", {}, None)
        return self.live[url]

    def deploy(self):
        entries = "".join(f"<url><loc>{url}</loc></url>" for url in idx.articles(self.root))
        (self.root / "sitemap.xml").write_text(
            f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{entries}</urlset>')
        idx.prepare(self.root)
        for path in self.root.iterdir():
            if path.suffix in (".json", ".txt"):
                self.live[idx.BASE + path.name] = path.read_text()
        self.live[self.url] = self.page.read_text()
        return json.loads(self.output.read_text().splitlines()[-1].split("=", 1)[1])

    def test_story_added_once_and_updated(self):
        self.deploy()
        url = idx.BASE + "story/"
        page = self.root / "story/index.html"
        page.parent.mkdir()
        page.write_text(self.html.replace(self.url, url))
        self.assertEqual(set(self.deploy()), {url})
        self.assertFalse(self.deploy())
        page.write_text(page.read_text().replace("内容", "问号"))
        self.assertEqual(set(self.deploy()), {url})
        page.write_text(self.html)
        with self.assertRaises(ValueError):
            self.deploy()

    def test_migrate_and_preserve_lastmod(self):
        self.page.write_text(self.html + '<script>{"datePublished":"2026-12-17"}</script>')
        self.deploy()
        address = idx.BASE + idx.MANIFEST
        previous = json.loads(self.live[address])
        previous.pop("lastmod")
        self.live[address] = json.dumps(previous)
        self.assertFalse(self.deploy())
        self.assertIn("<lastmod>2026-12-17</lastmod>", (self.root / "sitemap.xml").read_text())
        self.assertFalse(self.deploy())
        self.assertIn("submit=false", self.output.read_text().splitlines()[-2])
        self.page.write_text(self.html.replace("内容", "新内容"))
        self.deploy()
        self.assertNotEqual(json.loads(self.live[address])["lastmod"][self.url], "2026-12-17")

    @patch.object(idx, "urlopen")
    def test_delta(self, post):
        self.assertEqual(list(self.deploy()), [self.url])
        self.page.write_text(self.html + "<footer>revision</footer>")
        idx.submit(self.deploy())
        post.assert_not_called()
        self.page.write_text(self.html.replace("内容", "智慧屏"))
        other = self.root / "ai-coding/ai-001/index.html"
        other.parent.mkdir(parents=True)
        other.write_text(self.html.replace("open-source-lab/os-000", "ai-coding/ai-001"))
        self.assertEqual(set(self.deploy()), {self.url, idx.BASE + "ai-coding/ai-001/"})

    @patch.object(idx, "urlopen")
    def test_live_gate_and_response(self, post):
        changes = self.deploy()
        self.live[self.url] = self.html.replace("内容", "旧版")
        with self.assertRaises(RuntimeError):
            idx.submit(changes)
        post.assert_not_called()
        self.live[self.url] = self.html
        response = post.return_value.__enter__.return_value
        response.url = idx.ENDPOINT
        response.status = 202
        idx.submit(changes)
        request = post.call_args.args[0]
        payload = json.loads(request.data)
        self.assertEqual(request.full_url, idx.ENDPOINT)
        self.assertEqual(payload["urlList"], [self.url])
        self.assertEqual(self.live[payload["keyLocation"]], payload["key"])
        response.status = 403
        with self.assertRaises(RuntimeError):
            idx.submit(changes)
