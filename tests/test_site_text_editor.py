"""Build the site twice and check editable text, escaping and persistence."""
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class SiteTextEditorTest(unittest.TestCase):
    def test_catalog_and_overrides(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            db = root / "text.db"
            output = root / "public"
            env = dict(os.environ, GOLDENKEF_TEXT_DB=str(db))

            def build():
                subprocess.run([sys.executable, str(ROOT / "scripts/build-public-site.py"), str(output)], env=env, check=True)
                return json.loads((output / ".site-text-catalog.json").read_text(encoding="utf-8"))

            initial = build()
            for prefix in ("ru.home.", "ru.profile.", "ru.app.", "ru.mini_luckyjet.", "ru.mini_aviator.", "ru.support.", "ru.stats.", "hi.home."):
                self.assertTrue(any(k.startswith(prefix) for k in initial), prefix)

            def find(prefix, default):
                return next(k for k,v in initial.items() if k.startswith(prefix) and v["default"] == default)

            landing = find("ru.home.text.", "Уже есть аккаунт? Войти")
            profile = find("ru.profile.message.", "Ошибка соединения")
            app = find("ru.app.text.", "История раундов")
            support = find("ru.support.text.", "Новое обращение")
            edited = '<script>alert("test")</script> & текст'
            with sqlite3.connect(db) as c:
                c.execute("CREATE TABLE site_text_override(key TEXT PRIMARY KEY,value TEXT NOT NULL)")
                c.executemany("INSERT INTO site_text_override VALUES(?,?)", [
                    (landing,edited),(profile,edited),(app,"История наблюдений"),
                    (support,"Написать в поддержку"),("hi.home.heading","ऐतिहासिक जानकारी"),
                    ("ru.mini_luckyjet.nav.balance","Баланс LJ"),("ru.mini_aviator.nav.balance",edited),
                ])
            self.assertEqual(initial, build())
            home = (output / "index.html").read_text(encoding="utf-8")
            self.assertIn("&lt;script&gt;", home)
            self.assertNotIn(edited,home)
            self.assertIn("/app/profile/",home)
            profile_doc = (output / "app/profile/index.html").read_text(encoding="utf-8")
            self.assertIn(r"\u003c/script\u003e",profile_doc)
            self.assertNotIn(edited,profile_doc)
            self.assertIn("/api/site/account/auth/",profile_doc)
            app_doc=(output / "app/index.html").read_text(encoding="utf-8")
            self.assertIn("История наблюдений",app_doc)
            marker='<script type="application/json" id="miniCopyOverrides">'
            raw=app_doc.split(marker,1)[1].split("</script>",1)[0]
            values=json.loads(raw)
            self.assertEqual(values["ru.mini_luckyjet.nav.balance"],"Баланс LJ")
            self.assertEqual(values["ru.mini_aviator.nav.balance"],edited)
            self.assertNotIn(edited,raw)
            self.assertIn(r"\u003c/script\u003e",raw)
            self.assertIn(marker,(output/"aviator/index.html").read_text(encoding="utf-8"))
            self.assertIn("Написать в поддержку",(output / ".site-support.html").read_text(encoding="utf-8"))
            self.assertIn("ऐतिहासिक जानकारी",(output / "hi-in/index.html").read_text(encoding="utf-8"))
            with sqlite3.connect(db) as c:
                c.execute("DELETE FROM site_text_override WHERE key=?",(landing,))
            build()
            self.assertIn("Уже есть аккаунт? Войти",(output / "index.html").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
