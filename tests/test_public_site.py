"""Smoke tests for the public static site generator (no live data required)."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://goldenkef.xyz"
SLUGS = ("", "statistics", "history", "records", "distribution",
         "methodology", "model-accuracy", "faq", "about")


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.canonicals, self.links, self.robots = [], [], []
        self.h1 = 0
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "link" and a.get("rel") == "canonical":
            self.canonicals.append(a.get("href"))
        if tag == "a":
            self.links.append(a.get("href"))
        if tag == "meta" and a.get("name") == "robots":
            self.robots.append(a.get("content"))
        if tag == "h1":
            self.h1 += 1


class PublicSiteTests(unittest.TestCase):
    def build(self, directory, fixture):
        folder = Path(directory)
        data = folder / "round-view.json"
        if fixture is not None:
            data.write_text(json.dumps(fixture), encoding="utf-8")
        out = folder / "site"
        subprocess.run(
            [sys.executable, str(ROOT / "scripts/build-public-site.py"), str(out)],
            env={**os.environ, "GOLDENKEF_ROUND_VIEW": str(data)},
            check=True, capture_output=True, text=True)
        return out

    def fixture(self, latest):
        return {"average": {"count": 4, "mean": 3.0, "latest": latest},
                "chart_rounds": [["a", 1], ["b", 2], ["c", 4], ["d", 5]],
                "highs": {"all": {"value": 5}}}

    def test_pages_and_indexing(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = self.build(tmp, None)
            ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
            urls = {x.text for x in ElementTree.parse(out / "sitemap.xml").findall(".//s:loc", ns)}
            self.assertEqual(urls, {BASE + ("/" + s + "/" if s else "/") for s in SLUGS})
            for slug in SLUGS:
                with self.subTest(slug=slug):
                    page = Page(out / slug / "index.html")
                    self.assertEqual(page.canonicals, [BASE + ("/" + slug + "/" if slug else "/")])
                    self.assertEqual(page.h1, 1)
                    self.assertFalse(any("noindex" in x for x in page.robots))
            home = Page(out / "index.html")
            for slug in SLUGS[1:]:
                self.assertIn("/" + slug + "/", home.links)
            for slug in ("app", "app/profile"):
                self.assertTrue(any("noindex" in x for x in Page(out / slug / "index.html").robots))
            self.assertIn("Sitemap: " + BASE + "/sitemap.xml", (out / "robots.txt").read_text())

    def test_fresh_and_stale_snapshots(self):
        for age, expected in [(0, "Распределение последних 4 наблюдений"),
                              (600, "Свежие данные временно недоступны")]:
            with self.subTest(age=age), tempfile.TemporaryDirectory() as tmp:
                latest = (datetime.now(timezone.utc) - timedelta(seconds=age)).isoformat()
                out = self.build(tmp, self.fixture(latest))
                page = (out / "distribution/index.html").read_text(encoding="utf-8")
                self.assertIn(expected, page)
                if age == 0:
                    self.assertIn("25.0%", page)
                else:
                    self.assertNotIn("Распределение последних 4 наблюдений", page)


if __name__ == "__main__":
    unittest.main()
