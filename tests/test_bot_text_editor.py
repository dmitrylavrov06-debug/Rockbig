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

    def test_start_caption_reads_welcome_edits_and_reset(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(partner, "DB", str(Path(tmp) / "bot.db")):
            status = "Доступ открыт."
            self.assertEqual(partner.start_caption(status), (None, status))
            with sqlite3.connect(partner.DB) as db:
                db.execute("CREATE TABLE site_text_override(key TEXT PRIMARY KEY, value TEXT)")
                db.execute("INSERT INTO site_text_override VALUES ('ru.bot.welcome_info', 'Описание')")
            self.assertEqual(partner.start_caption(status), (None, "Описание\n\n" + status))
            with sqlite3.connect(partner.DB) as db:
                db.execute("INSERT INTO site_text_override VALUES ('ru.bot.welcome_title', 'Привет!')")
            self.assertEqual(partner.start_caption(status), (None, "Привет!\n\nОписание\n\n" + status))
            long_status = "✈" * 1010
            self.assertEqual(partner.start_caption(long_status), ("Привет!\n\nОписание", long_status))
            with sqlite3.connect(partner.DB) as db:
                db.execute("DELETE FROM site_text_override")
            self.assertEqual(partner.start_caption(status), (None, status))

    def test_aviator_menu(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(partner, "DB", str(Path(tmp) / "bot.db")):
            self.assertTrue(partner.bot_menu_matches("menu_aviator", "✈️ Aviator"))
            self.assertFalse(partner.bot_menu_matches("menu_aviator", "/aviator"))
            self.assertIn("ru.bot.menu_aviator", partner.bot_text_catalog())
            with self.assertRaises(ValueError):
                partner.validate_bot_text("menu_aviator", "🚀 Открыть приложение")

    def test_aviator_demo(self):
        from datetime import datetime, timezone
        now = datetime(2026, 12, 7, 16, 0, tzinfo=timezone.utc)
        with patch.dict("os.environ", {"GOLDENKEF_AVIATOR_MODE": "demo"}):
            msg = partner.aviator_bot_summary(now=now)
            self.assertIn("ДЕМО", msg)
            self.assertIn("не реальные раунды", msg)
            self.assertIn("Не прогноз", msg)
            self.assertEqual(msg, partner.aviator_bot_summary(now=now))
        example, values = partner.aviator_demo_values(123456)
        self.assertEqual(len(values), 100)
        self.assertTrue(all(100 <= v <= 1000 for v in [example, *values]))
        self.assertEqual(values[:-1], partner.aviator_demo_values(123457)[1][1:])

    def test_aviator_summary(self):
        import json
        from datetime import datetime, timezone, timedelta
        now = datetime(2026, 12, 7, 16, 0, tzinfo=timezone.utc)
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "aviator.json"
            self.assertIn("недоступна", partner.aviator_bot_summary(source, now))
            data = {"game": "aviator", "updated_at": now.isoformat(),
                    "rounds": [[str(i), i + 1] for i in range(100)]}
            def summary():
                source.write_text(json.dumps(data))
                return partner.aviator_bot_summary(source, now)
            self.assertIn("5.50×", summary())
            self.assertIn("50.50×", summary())
            self.assertIn("не предсказывает", summary())
            data["rounds"] = data["rounds"][:3]
            self.assertIn("Недостаточно данных", summary())
            data["rounds"].append(data["rounds"][0])
            self.assertIn("недоступна", summary())
            data["rounds"].pop()
            data["game"] = "luckyjet"
            self.assertIn("недоступна", summary())
            data["game"] = "aviator"
            data["updated_at"] = (now - timedelta(minutes=6)).isoformat()
            self.assertIn("устарели", summary())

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
