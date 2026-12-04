import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import partner


class BotTextTest(unittest.TestCase):
    def test_catalog_and_live_overrides(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(partner, "DB", str(Path(tmp) / "bot.db")):
            self.assertEqual(partner.bot_text("menu_app"), "🚀 Открыть приложение")
            self.assertTrue(partner.bot_menu_matches("menu_app", "🚀 Открыть приложение"))
            self.assertFalse(partner.bot_menu_matches("menu_app", None))
            with sqlite3.connect(partner.DB) as c:
                c.execute("CREATE TABLE site_text_override(key TEXT PRIMARY KEY, value TEXT NOT NULL)")
                c.executemany("INSERT INTO site_text_override VALUES (?,?)", [
                    ("ru.bot.menu_app", "Приложение"),
                    ("ru.bot.support_received", "Заявка {ticket} принята"),
                    ("ru.bot.registered_title", "Регистрация готова"),
                    ("ru.bot.deposit_title", "Учтено:"),
                ])
            self.assertEqual(partner.bot_text("menu_app"), "Приложение")
            self.assertTrue(partner.bot_menu_matches("menu_app", "Приложение"))
            self.assertTrue(partner.bot_menu_matches("menu_app", "🚀 Открыть приложение"))
            self.assertFalse(partner.bot_menu_matches("menu_support", "Приложение"))
            self.assertEqual(partner.bot_text("support_received", ticket=42), "Заявка 42 принята")
            notice = partner.stage_text(True, 0, False)
            self.assertTrue(notice.startswith("✅ Регистрация подтверждена!"))
            self.assertTrue(partner.render_bot_stage_copy(notice).startswith("Регистрация готова"))
            from decimal import Decimal
            deposit = partner.render_bot_stage_copy(partner.stage_text(True, Decimal("7.50"), True))
            self.assertIn("7.50 $ из 20 $", deposit)
            self.assertIn("12.50 $", deposit)
            with sqlite3.connect(partner.DB) as c:
                c.execute("DELETE FROM site_text_override WHERE key='ru.bot.menu_app'")
            self.assertEqual(partner.bot_text("menu_app"), "🚀 Открыть приложение")

    def test_validation(self):
        for value in ("Без номера", "{ticket.__class__}", "{ticket!r}", "{ticket:1000}", "{other}"):
            with self.assertRaises(ValueError):
                partner.validate_bot_text("support_received", value)
        for value in ("/start", "🎧 Поддержка", "a\nb", "🚀" * 25):
            with self.assertRaises(ValueError):
                partner.validate_bot_text("menu_app", value)
        partner.validate_bot_text("support_received", "Заявка {ticket} принята")
        self.assertEqual(partner.bot_text_catalog()["ru.bot.support_received"]["placeholders"], ["ticket"])


if __name__ == "__main__":
    unittest.main()
