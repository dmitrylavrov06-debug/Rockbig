#!/usr/bin/env python3
"""Check the generated public HTML and sitemap without network requests."""
from html.parser import HTMLParser
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit
from xml.etree import ElementTree

BASE = "https://goldenkef.xyz"
NS = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
MAX_PUBLIC_HTML_BYTES = 64 * 1024
MAX_CSS_BYTES = 8 * 1024
REQUIRED = {"", "statistics", "history", "records", "distribution",
            "methodology", "model-accuracy", "mean-median", "sample-quality", "randomness", "faq", "about"}


class Page(HTMLParser):
    def __init__(self, filename):
        super().__init__()
        self.h1 = 0
        self.canonical = []
        self.robots = []
        self.descriptions = []
        self.titles = []
        self.in_title = False
        self.links = set()
        self.images = []
        self.external_scripts = []
        self.feed(filename.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "h1":
            self.h1 += 1
        elif tag == "title":
            self.in_title = True
        elif tag == "link" and a.get("rel") == "canonical":
            self.canonical.append(a.get("href"))
        elif tag == "meta" and a.get("name") == "robots":
            self.robots.append(a.get("content", ""))
        elif tag == "meta" and a.get("name") == "description":
            self.descriptions.append(a.get("content", ""))
        elif tag == "img":
            self.images.append(a)
        elif tag == "script" and a.get("src"):
            self.external_scripts.append(a["src"])
        elif tag == "a":
            self.links.add(a.get("href", ""))

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.titles.append(data.strip())


def verify(root):
    urls = [node.text for node in ElementTree.parse(root / "sitemap.xml")
            .findall(".//s:loc", NS)]
    if not urls or len(urls) != len(set(urls)):
        raise ValueError("Empty sitemap or duplicate URL")
    pages = {}
    for url in urls:
        if not url or not url.startswith(BASE + "/"):
            raise ValueError(f"Unexpected origin: {url!r}")
        path = urlsplit(url).path
        slug = path.strip("/")
        if slug not in REQUIRED and not re.fullmatch(r"history/\d{4}-\d{2}-\d{2}", slug):
            raise ValueError(f"Unexpected sitemap path: {path}")
        if url != BASE + ("/" + slug + "/" if slug else "/"):
            raise ValueError(f"Noncanonical sitemap URL: {url}")
        filename = root / slug / "index.html"
        if filename.stat().st_size > MAX_PUBLIC_HTML_BYTES:
            raise ValueError(f"Public HTML exceeds size budget: {url}")
        page = Page(filename)
        if page.external_scripts:
            raise ValueError(f"Unexpected external scripts on public page: {url}")
        for img in page.images:
            if "alt" not in img:
                raise ValueError(f"Image missing alt attribute: {url}")
            if img.get("fetchpriority") == "high" and img.get("loading") == "lazy":
                raise ValueError(f"Critical image is lazy-loaded: {url}")
        if page.canonical != [url] or page.h1 != 1:
            raise ValueError(f"Canonical or H1 mismatch: {url}")
        if not any(page.titles) or len(page.descriptions) != 1 or not page.descriptions[0]:
            raise ValueError(f"Missing title or description: {url}")
        if any("noindex" in x.lower() for x in page.robots):
            raise ValueError(f"Indexed page has noindex: {url}")
        pages[slug] = page

    if not REQUIRED <= pages.keys():
        raise ValueError(f"Missing required pages: {REQUIRED - pages.keys()}")
    for slug in REQUIRED - {""}:
        if "/" + slug + "/" not in pages[""].links:
            raise ValueError(f"Home navigation missing {slug}")
    for slug in pages.keys() - REQUIRED:
        if "/" + slug + "/" not in pages["history"].links:
            raise ValueError(f"History navigation missing {slug}")
    for slug in ("app", "app/profile"):
        page = Page(root / slug / "index.html")
        if not any("noindex" in x.lower() for x in page.robots):
            raise ValueError(f"Missing noindex: {slug}")
    if "Sitemap: " + BASE + "/sitemap.xml" not in (root / "robots.txt").read_text():
        raise ValueError("Missing sitemap declaration in robots.txt")
    if not (root / "style.css").is_file():
        raise ValueError("Missing stylesheet")
    if (root / "style.css").stat().st_size > MAX_CSS_BYTES:
        raise ValueError("Public CSS exceeds size budget")
    print(f"Verified {len(pages)} public URLs, metadata, navigation, app noindex, and static size budgets.")


if __name__ == "__main__":
    try:
        verify(Path(sys.argv[1]))
    except (OSError, ValueError, ElementTree.ParseError, IndexError) as exc:
        sys.exit(f"Public site verification failed: {exc}")
