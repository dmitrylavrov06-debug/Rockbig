"""Smoke checks for the isolated Hindi public information site."""
import subprocess
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
ROUTES = ("", "learn", "statistics", "history", "faq")


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.lang = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "html":
            self.lang = attrs.get("lang")
        if tag == "a":
            self.links.append(attrs.get("href", ""))


class HindiSiteTest(unittest.TestCase):
    def test_build_and_navigation(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp)
            subprocess.run(
                [sys.executable, str(ROOT / "scripts/build-public-site.py"), tmp],
                check=True,
            )
            self.assertTrue((output / "hi-in/style.css").is_file())
            self.assertTrue((output / "index.html").is_file())
            self.assertTrue((output / "app/profile/index.html").is_file())
            sitemap = ElementTree.parse(output / "sitemap.xml")
            urls = {node.text for node in sitemap.iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")}
            for route in ROUTES:
                with self.subTest(route=route):
                    doc = (output / "hi-in" / route / "index.html").read_text(encoding="utf-8")
                    parser = Links()
                    parser.feed(doc)
                    self.assertEqual(parser.lang, "hi-IN")
                    self.assertIn("केवल शैक्षिक जानकारी", doc)
                    self.assertNotIn("/api/site/account/partner", doc)
                    self.assertNotIn("<form", doc)
                    self.assertGreaterEqual(len(parser.links), 6)
                    for href in parser.links:
                        self.assertTrue(href.startswith("/hi-in/"), href)
                        self.assertTrue((output / href.lstrip("/") / "index.html").is_file(), href)
                    url = "https://goldenkef.xyz/hi-in/" + (route + "/" if route else "")
                    self.assertIn(url, urls)


if __name__ == "__main__":
    unittest.main()
