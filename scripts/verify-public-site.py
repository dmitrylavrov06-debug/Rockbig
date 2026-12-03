#!/usr/bin/env python3
"""Check the generated public HTML and sitemap without network requests."""
from html.parser import HTMLParser
from pathlib import Path
import re
import json
import sys
import argparse
from urllib.parse import urlsplit
from xml.etree import ElementTree

BASE = "https://goldenkef.xyz"
NS = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
MAX_PUBLIC_HTML_BYTES = 64 * 1024
MAX_CSS_BYTES = 8 * 1024
REQUIRED = {"", "statistics", "history", "records", "distribution",
            "methodology", "model-accuracy", "mean-median", "sample-quality", "randomness", "faq", "about", "regional-restrictions", "responsible-gaming", "disclaimer"}


LOCALE_ARTICLES = {lang: REQUIRED - {""} for lang in ("hi", "pt-br")}
RETIRED_PUBLIC_LANGUAGES = ("uk", "en", "es", "de", "fr", "it", "pl", "tr")
LOCALIZED = {lang+"/"+slug for lang, articles in LOCALE_ARTICLES.items() for slug in articles}
LOCALIZED_HOMES = set(LOCALE_ARTICLES)


class Page(HTMLParser):
    def __init__(self, filename):
        super().__init__()
        self.h1 = 0
        self.canonical = []
        self.robots = []
        self.descriptions = []
        self.titles = []
        self.in_title = False
        self.title_count = 0
        self.viewport = False
        self.charset = False
        self.stylesheets = []
        self.links = set()
        self.alternates = []
        self.lang = None
        self.images = []
        self.external_scripts = []
        self.jsonld = []
        self.jsonld_parts = None
        self.feed(filename.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.lang = a.get("lang")
        elif tag == "link" and a.get("rel") == "alternate" and a.get("hreflang"):
            self.alternates.append((a["hreflang"], a.get("href")))
        elif tag == "h1":
            self.h1 += 1
        elif tag == "title":
            self.in_title = True
            self.title_count += 1
        elif tag == "meta" and a.get("name") == "viewport":
            self.viewport = bool(a.get("content"))
        elif tag == "meta" and a.get("charset", "").lower() == "utf-8":
            self.charset = True
        elif tag == "link" and a.get("rel") == "stylesheet":
            self.stylesheets.append(a.get("href", ""))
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
        elif tag == "script" and a.get("type") == "application/ld+json":
            self.jsonld_parts = []
        elif tag == "a":
            self.links.add(a.get("href", ""))

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        elif tag == "script" and self.jsonld_parts is not None:
            self.jsonld.append(json.loads("".join(self.jsonld_parts)))
            self.jsonld_parts = None

    def handle_data(self, data):
        if self.in_title:
            self.titles.append(data.strip())
        if self.jsonld_parts is not None:
            self.jsonld_parts.append(data)


def verify_schema(page, url, slug, lang):
    site = {"@type": "WebSite", "@id": BASE+"/#website",
            "url": BASE+"/", "name": "GOLDEN KEF"}
    kind = "AboutPage" if slug.split("/")[-1] == "about" else "WebPage"
    expected_page = {"@type": kind, "@id": url+"#webpage", "url": url,
                     "name": "".join(page.titles), "description": page.descriptions[0],
                     "inLanguage": lang, "isPartOf": {"@id": site["@id"]}}
    graph = [site, expected_page] if not slug else [expected_page]
    if page.jsonld != [{"@context": "https://schema.org", "@graph": graph}]:
        raise ValueError(f"JSON-LD does not match page metadata: {url}")


def verify_local_path(root, href, page_url, *, file_only=False):
    parts = urlsplit(href)
    if parts.scheme or parts.netloc:
        if parts.scheme == "http":
            raise ValueError(f"Insecure HTTP link: {page_url} -> {href}")
        if parts.netloc != urlsplit(BASE).netloc:
            return
    if not parts.path.startswith("/") or ".." in parts.path.split("/"):
        raise ValueError(f"Unexpected local path: {page_url} -> {href}")
    target = root / parts.path.lstrip("/")
    if not target.resolve().is_relative_to(root.resolve()):
        raise ValueError(f"Local path escapes output: {page_url} -> {href}")
    if not file_only and target.is_dir():
        target = target / "index.html"
    if not target.is_file():
        raise ValueError(f"Missing local target: {page_url} -> {href}")


def verify(root, *, assets=False):
    urls = [node.text for node in ElementTree.parse(root / "sitemap.xml")
            .findall(".//s:loc", NS)]
    if not urls or len(urls) != len(set(urls)):
        raise ValueError("Empty sitemap or duplicate URL")
    pages = {}
    seen_titles = set()
    seen_descriptions = set()
    for url in urls:
        if not url or not url.startswith(BASE + "/"):
            raise ValueError(f"Unexpected origin: {url!r}")
        path = urlsplit(url).path
        slug = path.strip("/")
        if slug not in REQUIRED | LOCALIZED | LOCALIZED_HOMES and not re.fullmatch(r"history/\d{4}-\d{2}-\d{2}", slug):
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
        if page.title_count != 1 or not any(page.titles) or len(page.descriptions) != 1 or not page.descriptions[0]:
            raise ValueError(f"Missing title or description: {url}")
        title = "".join(page.titles)
        desc = page.descriptions[0]
        if title in seen_titles or desc in seen_descriptions:
            raise ValueError(f"Duplicate public metadata: {url}")
        seen_titles.add(title)
        seen_descriptions.add(desc)
        if not page.viewport or not page.charset:
            raise ValueError(f"Missing viewport or UTF-8 charset: {url}")
        for href in page.links:
            parsed = urlsplit(href)
            if not parsed.netloc or parsed.netloc == urlsplit(BASE).netloc:
                if parsed.path.strip("/").split("/", 1)[0] in RETIRED_PUBLIC_LANGUAGES:
                    raise ValueError(f"Retired locale link: {url}: {href}")
            verify_local_path(root, href, url)
        for href in page.stylesheets:
            verify_local_path(root, href, url, file_only=True)
        if assets:
            for img in page.images:
                verify_local_path(root, img.get("src", ""), url, file_only=True)
        if any("noindex" in x.lower() for x in page.robots):
            raise ValueError(f"Indexed page has noindex: {url}")
        pages[slug] = page

    if not (REQUIRED | LOCALIZED | LOCALIZED_HOMES) <= pages.keys():
        raise ValueError(f"Missing required pages: {(REQUIRED | LOCALIZED | LOCALIZED_HOMES) - pages.keys()}")
    for slug in REQUIRED - {""}:
        if "/" + slug + "/" not in pages[""].links:
            raise ValueError(f"Home navigation missing {slug}")
    for slug in pages.keys() - REQUIRED - LOCALIZED - LOCALIZED_HOMES:
        if "/" + slug + "/" not in pages["history"].links:
            raise ValueError(f"History navigation missing {slug}")
    for slug, page in pages.items():
        lang = slug if slug in LOCALIZED_HOMES else slug.split("/", 1)[0] if slug in LOCALIZED else "ru"
        article = "" if slug in LOCALIZED_HOMES else slug.split("/", 1)[1] if slug in LOCALIZED else slug
        if page.lang != lang:
            raise ValueError(f"Incorrect HTML language: {slug}")
        verify_schema(page, page.canonical[0], slug, lang)
        if article in REQUIRED - {""}:
            expected = {(code, BASE + ("/" if code == "ru" else "/" + code + "/") + article + "/")
                        for code in ("ru", *LOCALE_ARTICLES) if code == "ru" or article in LOCALE_ARTICLES[code]}
            if len(page.alternates) != len(expected) or set(page.alternates) != expected:
                raise ValueError(f"Incorrect hreflang group: {slug}")
            for code, url in expected:
                if urlsplit(url).path not in page.links:
                    raise ValueError(f"Missing language switch link: {slug}")
        elif page.alternates:
            raise ValueError(f"Unexpected hreflang on untranslated page: {slug}")
        if lang in LOCALE_ARTICLES:
            for href in page.links:
                parsed = urlsplit(href)
                if parsed.path.startswith("/app/") or parsed.path.startswith("/api/") or parsed.netloc.lower() in {"t.me", "telegram.me"}:
                    raise ValueError(f"Unexpected commercial entry link: {slug}")
    for lang, articles in LOCALE_ARTICLES.items():
        if "/" + lang + "/" not in pages[""].links:
            raise ValueError(f"Missing localized homepage link: {lang}")
        for href in ("/", *("/"+code+"/" for code in LOCALIZED_HOMES), *("/"+lang+"/"+item+"/" for item in articles)):
            if href not in pages[lang].links:
                raise ValueError(f"Missing localized homepage navigation: {lang}: {href}")

    for lang in RETIRED_PUBLIC_LANGUAGES:
        for article in REQUIRED:
            candidate = root / lang / article / "index.html"
            if candidate.is_file():
                html = candidate.read_text(encoding="utf-8")
                url = BASE + "/" + lang + "/" + (article + "/" if article else "")
                if f'<html lang="{lang}">' in html and f'<link rel="canonical" href="{url}">' in html and "GOLDEN KEF" in html:
                    raise ValueError(f"Retired generated locale remains: {url}")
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
    print(f"Verified {len(pages)} public URLs, metadata, navigation, app noindex, and static size budgets and JSON-LD.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--assets", action="store_true", help="Verify local images in a complete staged informational build")
    args = parser.parse_args()
    try:
        verify(args.root, assets=args.assets)
    except (OSError, ValueError, ElementTree.ParseError, IndexError) as exc:
        sys.exit(f"Public site verification failed: {exc}")
