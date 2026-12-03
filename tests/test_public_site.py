"""Smoke tests for the public static site generator (no live data required)."""
import json
import os
from pathlib import Path
import subprocess
import sqlite3
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from xml.etree import ElementTree
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://goldenkef.xyz"
SLUGS = ("", "statistics", "history", "records", "distribution",
         "methodology", "model-accuracy", "mean-median", "sample-quality", "randomness", "faq", "about", "regional-restrictions", "responsible-gaming", "disclaimer")

LOCALIZED = tuple(lang+"/"+slug for lang in ("uk", "en") for slug in SLUGS if slug) + tuple(
    lang+"/"+slug for lang in ("pt-br", "es") for slug in ("methodology", "model-accuracy", "faq", "about", "regional-restrictions", "responsible-gaming", "disclaimer"))

SAFETY_ONLY_LANGS = ("de", "fr", "it", "pl", "tr")
SAFETY_SLUGS = ("regional-restrictions", "responsible-gaming", "disclaimer")
LOCALIZED += tuple(lang+"/"+slug for lang in SAFETY_ONLY_LANGS for slug in SAFETY_SLUGS)
LOCALIZED_HOMES = ("uk", "en", "pt-br", "es", *SAFETY_ONLY_LANGS)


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
    def build(self, directory, fixture, archive=None):
        folder = Path(directory)
        data = folder / "round-view.json"
        if fixture is not None:
            data.write_text(json.dumps(fixture), encoding="utf-8")
        out = folder / "site"
        env = {**os.environ, "GOLDENKEF_ROUND_VIEW": str(data)}
        env.pop("GOLDENKEF_HISTORY_DB", None)
        env.pop("GOLDENKEF_ARCHIVE_DAYS", None)
        if archive is not None:
            env["GOLDENKEF_HISTORY_DB"] = str(archive)
        subprocess.run(
            [sys.executable, str(ROOT / "scripts/build-public-site.py"), str(out)],
            env=env,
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
            self.assertEqual(urls, {BASE + ("/" + s + "/" if s else "/") for s in (*SLUGS, *LOCALIZED, *LOCALIZED_HOMES)})
            for slug in (*SLUGS, *LOCALIZED, *LOCALIZED_HOMES):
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

    def test_partial_locale_groups(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = self.build(tmp, None)
            for lang, phrase in (("pt-br", "Sinais de Lucky Jet"), ("es", "Señales de Lucky Jet")):
                self.assertIn("/"+lang+"/about/", Page(out / "index.html").links)
                html = (out / lang / "model-accuracy/index.html").read_text(encoding="utf-8")
                self.assertIn(phrase, html)
                self.assertIn("hreflang=\""+lang+"\"", html)
                self.assertFalse((out / lang / "statistics/index.html").exists())
                self.assertNotIn("hreflang=\""+lang+"\"", (out / "statistics/index.html").read_text(encoding="utf-8"))
                self.assertNotIn("t.me/", html)
                self.assertNotIn("/app/profile/", html)

    def test_neutral_safety_notices(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = self.build(tmp, None)
            for lang in ("ru", "uk", "en", "pt-br", "es", *SAFETY_ONLY_LANGS):
                for slug in ("regional-restrictions", "responsible-gaming", "disclaimer"):
                    with self.subTest(lang=lang, slug=slug):
                        folder = out if lang == "ru" else out / lang
                        html = (folder / slug / "index.html").read_text(encoding="utf-8")
                        for text in ("Gametrade", "Transtrade", "legal@goldenkef.xyz", "t.me/", "/app/profile/"):
                            self.assertNotIn(text, html)
                        for code in ("ru", "uk", "en", "pt-br", "es", *SAFETY_ONLY_LANGS):
                            self.assertIn(f'hreflang="{code}"', html)

    def test_safety_only_locales(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = self.build(tmp, None)
            home = Page(out / "index.html")
            for lang in SAFETY_ONLY_LANGS:
                self.assertIn(f"/{lang}/regional-restrictions/", home.links)
                for missing in ("about", "methodology", "model-accuracy"):
                    self.assertFalse((out / lang / missing / "index.html").exists())
                    self.assertNotIn(f'hreflang="{lang}"', (out / missing / "index.html").read_text(encoding="utf-8"))
                for slug in SAFETY_SLUGS:
                    page = Page(out / lang / slug / "index.html")
                    self.assertIn(f"/{lang}/regional-restrictions/", page.links)
                    self.assertNotIn(f"/{lang}/methodology/", page.links)
                    self.assertFalse(any(link.startswith(("/app/", "/api/", "https://t.me/")) for link in page.links if link))
            subprocess.run([sys.executable, str(ROOT / "scripts/verify-public-site.py"), str(out)], check=True, capture_output=True, text=True)

    def test_localized_homepages(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = self.build(tmp, None)
            for lang in LOCALIZED_HOMES:
                with self.subTest(lang=lang):
                    html = (out / lang / "index.html").read_text(encoding="utf-8")
                    self.assertIn(f'<html lang="{lang}">', html)
                    self.assertIn('<button type="button" disabled', html)
                    self.assertIn('id="registration-notice"', html)
                    self.assertNotIn("/app/", html)
                    self.assertNotIn("t.me/", html)
                    self.assertNotIn('rel="alternate"', html)
                    self.assertIn(f"/{lang}/", Page(out / "index.html").links)
            subprocess.run([sys.executable, str(ROOT / "scripts/verify-public-site.py"), str(out)], check=True, capture_output=True, text=True)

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


    def test_archive_quality_and_sitemap(self):
        with tempfile.TemporaryDirectory() as tmp:
            database = Path(tmp) / "history.db"
            kyiv = ZoneInfo("Europe/Kyiv")
            today = datetime.now(kyiv).replace(hour=0, minute=0, second=0, microsecond=0)
            valid = today - timedelta(days=1)
            sparse = today - timedelta(days=2)
            conflict = today - timedelta(days=3)
            with sqlite3.connect(database) as db:
                db.execute("CREATE TABLE rounds (round_id TEXT, multiplier REAL, observed_at TEXT, source TEXT)")
                rows = []
                for day, prefix, hours in [(valid, "v", 20), (sparse, "s", 2),
                                           (conflict, "c", 20), (today, "t", 20)]:
                    for i in range(120):
                        at = day + timedelta(hours=i % hours, minutes=i // hours)
                        rows.append((prefix + str(i), 1 + i % 5, at.isoformat(), "luckyjet_real"))
                rows += [rows[0], ("wrong-source", 1000, valid.isoformat(), "demo"),
                         ("invalid", 0.5, valid.isoformat(), "luckyjet_real"),
                         ("c0", 99, conflict.isoformat(), "luckyjet_real")]
                db.executemany("INSERT INTO rounds VALUES (?,?,?,?)", rows)
            before = database.read_bytes()
            out = self.build(tmp, None, database)
            day = valid.date().isoformat()
            slug = "history/" + day
            page = out / slug / "index.html"
            self.assertEqual(Page(page).canonicals, [BASE + "/" + slug + "/"])
            self.assertIn("120 уникальных наблюдений", page.read_text(encoding="utf-8"))
            self.assertNotIn("wrong-source", page.read_text(encoding="utf-8"))
            self.assertIn("/" + slug + "/", Page(out / "history/index.html").links)
            sitemap = (out / "sitemap.xml").read_text()
            self.assertIn(BASE + "/" + slug + "/", sitemap)
            for excluded in (today, sparse, conflict):
                self.assertNotIn(excluded.date().isoformat(), sitemap)
            self.assertEqual(database.read_bytes(), before)
            self.build(tmp, None)
            self.assertFalse(page.exists())
            self.assertNotIn(BASE + "/" + slug + "/", (out / "sitemap.xml").read_text())


    def test_static_performance_budget(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = self.build(tmp, None)
            verifier = ROOT / "scripts/verify-public-site.py"
            command = [sys.executable, str(verifier), str(out)]
            subprocess.run(command, check=True, capture_output=True, text=True)
            css = out / "style.css"
            original = css.read_text(encoding="utf-8")
            self.assertNotIn("spaceDrift", original)
            css.write_text(" " * (8 * 1024 + 1), encoding="utf-8")
            failed = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(failed.returncode, 0)
            self.assertIn("CSS exceeds size budget", failed.stderr)
            css.write_text(original, encoding="utf-8")
            home = out / "index.html"
            home.write_text(home.read_text(encoding="utf-8").replace(
                "</head>", '<script src="https://example.invalid/external.js"></script></head>', 1),
                encoding="utf-8")
            failed = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(failed.returncode, 0)
            self.assertIn("Unexpected external scripts", failed.stderr)

    def test_localized_links_are_reciprocal(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = self.build(tmp, None)
            verifier = ROOT / "scripts/verify-public-site.py"
            command = [sys.executable, str(verifier), str(out)]
            subprocess.run(command, check=True, capture_output=True, text=True)
            page = out / "uk/statistics/index.html"
            html = page.read_text(encoding="utf-8")
            self.assertIn('<html lang="uk">', html)
            self.assertIn("Статистика коефіцієнтів", html)
            page.write_text(html.replace('hreflang="en" href=', 'hreflang="fr" href=', 1), encoding="utf-8")
            failed = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(failed.returncode, 0)
            self.assertIn("Incorrect hreflang group", failed.stderr)

    def test_schema_matches_metadata_and_rejects_fabricated_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = self.build(tmp, None)
            command = [sys.executable, str(ROOT / "scripts/verify-public-site.py"), str(out)]
            subprocess.run(command, check=True, capture_output=True, text=True)
            page = out / "en/about/index.html"
            html = page.read_text(encoding="utf-8")
            self.assertIn('"@type":"AboutPage"', html)
            self.assertIn('"inLanguage":"en"', html)
            self.assertIn('"@type":"WebSite"', (out / "index.html").read_text(encoding="utf-8"))
            page.write_text(html.replace('"inLanguage":"en"', '"inLanguage":"uk"', 1), encoding="utf-8")
            failed = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(failed.returncode, 0)
            self.assertIn("JSON-LD does not match page metadata", failed.stderr)
            page.write_text(html.replace('"@type":"AboutPage"', '"@type":"AboutPage","aggregateRating":{"ratingValue":5,"ratingCount":100}', 1), encoding="utf-8")
            failed = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(failed.returncode, 0)
            self.assertIn("JSON-LD does not match page metadata", failed.stderr)

    def test_private_staging_retains_current_on_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            env = {**os.environ, "HOME": str(home), "GOLDENKEF_ROUND_VIEW": str(home / "missing.json")}
            env.pop("GOLDENKEF_HISTORY_DB", None)
            env.pop("GOLDENKEF_ARCHIVE_DAYS", None)
            command = ["bash", str(ROOT / "scripts/stage-seo-release.sh")]
            subprocess.run(command, env=env, check=True, capture_output=True, text=True)
            state = home / ".local/share/goldenkef-seo"
            current = state / "current"
            first = current.resolve()
            self.assertTrue(current.is_symlink())
            self.assertTrue((current / "sitemap.xml").is_file())
            self.assertTrue((current / "assets/stages/welcome.webp").is_file())
            subprocess.run(command, env=env, check=True, capture_output=True, text=True)
            second = current.resolve()
            self.assertNotEqual(first, second)
            self.assertTrue(first.is_dir())
            env["GOLDENKEF_HISTORY_DB"] = str(home / "missing.db")
            failed = subprocess.run(command, env=env, capture_output=True, text=True)
            self.assertNotEqual(failed.returncode, 0)
            self.assertEqual(current.resolve(), second)
            self.assertEqual(len(list((state / "releases").iterdir())), 2)


    def test_editorial_content_and_sources(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = self.build(tmp, None)
            for slug in (*SLUGS[1:], *LOCALIZED):
                with self.subTest(slug=slug):
                    html = (out / slug / "index.html").read_text(encoding="utf-8")
                    self.assertEqual(html.count('class="card editorial"'), 1)
            for prefix in ("", "uk/", "en/"):
                stats = (out / (prefix + "statistics") / "index.html").read_text(encoding="utf-8")
                self.assertIn("https://www.itl.nist.gov/div898/handbook/eda/section3/eda351.htm", stats)
                about = (out / (prefix + "about") / "index.html").read_text(encoding="utf-8")
                self.assertIn("https://www.who.int/news-room/fact-sheets/detail/gambling", about)
            self.assertIn("Как пользоваться открытыми материалами", (out / "index.html").read_text(encoding="utf-8"))
            subprocess.run([sys.executable, str(ROOT / "scripts/verify-public-site.py"), str(out)],
                           check=True, capture_output=True, text=True)

    def test_learning_lab_only_on_intended_articles(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = self.build(tmp, None)
            for slug in (*SLUGS, *LOCALIZED):
                with self.subTest(slug=slug):
                    html = (out / slug / "index.html").read_text(encoding="utf-8")
                    expected = int(slug.split("/")[-1] in ("statistics", "mean-median", "distribution"))
                    self.assertEqual(html.count('id="learning-lab"'), expected)
                    if expected:
                        self.assertIn('<input id="learning-last" type="range"', html)
                        self.assertIn('data-median>2<', html)
            subprocess.run([sys.executable, str(ROOT / "scripts/verify-public-site.py"), str(out)],
                           check=True, capture_output=True, text=True)

    def test_final_release_links_and_assets(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = self.build(tmp, None)
            command = [sys.executable, str(ROOT / "scripts/verify-public-site.py"), str(out)]
            home = out / "index.html"
            html = home.read_text(encoding="utf-8")
            home.write_text(html.replace("</main>", '<a href="/nonexistent/">Broken</a></main>', 1),
                            encoding="utf-8")
            failed = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(failed.returncode, 0)
            self.assertIn("Missing local target", failed.stderr)
            home.write_text(html, encoding="utf-8")
            failed = subprocess.run(command + ["--assets"], capture_output=True, text=True)
            self.assertNotEqual(failed.returncode, 0)
            self.assertIn("Missing local target", failed.stderr)
            import shutil
            for asset in ("assets/golden-kef.webp", "assets/stages/welcome.webp"):
                target = out / asset
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / asset, target)
            subprocess.run(command + ["--assets"], check=True, capture_output=True, text=True)

if __name__ == "__main__":
    unittest.main()
