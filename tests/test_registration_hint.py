"""Check the editor and the Mini App response against an isolated database."""
import ast
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import partner


class RegistrationHintTest(unittest.TestCase):
    def test_save_and_reset(self):
        source = Path(__file__).resolve().parents[1] / "main.py"
        names = {"site_text_catalog", "site_text_schema", "admin_save_site_text", "mini_copy_catalog"}
        nodes = [n for n in ast.parse(source.read_text()).body
                 if isinstance(n, ast.FunctionDef) and n.name in names]
        for node in nodes:
            node.decorator_list = []
        with tempfile.TemporaryDirectory() as tmp, patch.object(partner, "access_progress") as progress:
            db = str(Path(tmp) / "test.db")
            scope = dict(DB=db, sqlite3=sqlite3, json=json, partner=partner, ADMIN=1,
                         Path=lambda p: Path(tmp) / Path(p).name, Header=lambda _: "",
                         SiteTextChange=SimpleNamespace, support_auth=lambda _: 1)
            exec(compile(ast.Module(body=nodes, type_ignores=[]), str(source), "exec"), scope)
            save = scope["admin_save_site_text"]
            with patch.object(partner, "DB", db):
                progress.return_value = (False, 0, False)
                original = partner.stage(1)["text"]
                self.assertIn("Когда партнёр подтвердит аккаунт", original)
                key = "ru.mini_luckyjet.registration.hint"
                value = "Первая строка.\nВторая строка."
                save(SimpleNamespace(key=key, value=value, revision=0))
                self.assertEqual(partner.stage(1)["text"], original.replace(partner.REGISTRATION_HINT, value))
                self.assertEqual(partner.stage_text(False, 0, False), original)
                self.assertTrue(partner.stage(1, "aviator")["text"].endswith(partner.REGISTRATION_HINT))
                save(SimpleNamespace(key="ru.mini_aviator.registration.hint", value="Иной текст", revision=1))
                self.assertTrue(partner.stage(1, "aviator")["text"].endswith("Иной текст"))
                for args in [(True, 0, False), (True, 5, True), (True, 20, True)]:
                    progress.return_value = args
                    self.assertEqual(partner.stage(1)["text"], partner.stage_text(*args))
                save(SimpleNamespace(key=key, value=None, revision=2))
                progress.return_value = (False, 0, False)
                self.assertEqual(partner.stage(1)["text"], original)
