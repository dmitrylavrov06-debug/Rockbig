"""Exercise the real invitation, local postback processing and callback without Telegram."""
import ast
import asyncio
import logging
from pathlib import Path
import re
import sqlite3
import tempfile
from types import SimpleNamespace as Obj
import unittest
from unittest.mock import AsyncMock, patch

import partner


def handlers():
    source = Path(__file__).resolve().parents[1] / "admin_history.py"
    wanted = {"registration_check_button", "check_registration", "send_invitation",
              "add_recovery_button", "recover_account"}
    nodes = [n for n in ast.parse(source.read_text()).body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
             and n.name in wanted]
    for node in nodes:
        node.decorator_list = []
    env = dict(InlineKeyboardButton=Obj, InlineKeyboardMarkup=Obj, InputMediaPhoto=Obj,
               banner=str, partner=partner, sqlite3=sqlite3, logging=logging, re=re, asyncio=asyncio)
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(source), "exec"), env)
    return Obj(**{key: env[key] for key in wanted})


class CheckRegistration(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        db = patch.object(partner, "DB", str(Path(tmp.name) / "test.db"))
        db.start()
        self.addCleanup(db.stop)
        with sqlite3.connect(partner.DB) as c:
            c.executescript("""
                CREATE TABLE settings(k TEXT PRIMARY KEY, v TEXT);
                CREATE TABLE users(id INTEGER PRIMARY KEY, active INTEGER DEFAULT 0);
                CREATE TABLE site_text_override(key TEXT PRIMARY KEY, value TEXT);
            """)
        partner.initialize()
        partner.configure("https://example.org/join")
        partner.visit(73, start_tag="")
        self.api = handlers()
        self.msg = Obj(from_user=Obj(id=73, full_name="Demo", username="demo"),
                       chat=Obj(id=73, type="private"), answer_photo=AsyncMock(), edit_media=AsyncMock())

    async def invite(self):
        await self.api.send_invitation(self.msg)
        return self.msg.answer_photo.await_args.kwargs["reply_markup"].inline_keyboard

    def callback(self, data):
        return Obj(answer=AsyncMock(), data=data, message=self.msg, from_user=self.msg.from_user)

    async def check(self, data):
        cb = self.callback(data)
        await self.api.check_registration(cb)
        cb.answer.assert_awaited_once()
        self.assertTrue(cb.answer.await_args.kwargs["show_alert"])
        return cb.answer.await_args.args[0]

    def dump(self):
        with sqlite3.connect(partner.DB) as c:
            return list(c.iterdump())

    async def test_wait_then_postback(self):
        rows = await self.invite()
        data = rows[1][0].callback_data
        self.assertEqual(rows[1][0].text, "✅ Я зарегистрировался")
        self.assertTrue(data.startswith("regcheck:"))
        self.assertIn(data.split(":")[1], rows[0][0].url)
        before = self.dump()
        for _ in range(2):
            self.assertEqual(await self.check(data),
                             "Ждём активации аккаунта. Регистрироваться повторно не нужно. "
                             "Я напишу сюда, когда придёт ответ. Если ждёшь давно, обратись в поддержку.")
        self.assertEqual(self.dump(), before)
        self.assertIsNone(partner.next_notice())
        self.assertTrue(partner.conversion(data.split(":")[1], "registration"))
        before = self.dump()
        self.assertIn("подтверждена", await self.check(data))
        self.assertEqual(self.dump(), before)
        self.assertIsNotNone(partner.next_notice())
        self.assertFalse(any(getattr(row[0], "callback_data", "").startswith("regcheck:") for row in await self.invite()))

    async def test_account_reset(self):
        data = (await self.invite())[1][0].callback_data
        click = data.split(":")[1]
        partner.conversion(click, "registration")
        token = partner.request_registration_reset(73, click)
        await self.api.recover_account(self.callback("recover:yes:" + token))
        self.assertEqual(self.msg.edit_media.await_args.args[0].caption,"Новая ссылка готова. Зарегистрируйся по кнопке ниже. Промокод BIGROCKET")
        rows = self.msg.edit_media.await_args.kwargs["reply_markup"].inline_keyboard
        self.assertIn("устарела", await self.check(data))
        self.assertIn("Ждём", await self.check(rows[1][0].callback_data))

    async def test_private_and_stale(self):
        data = (await self.invite())[1][0].callback_data
        self.assertIn("устарела", await self.check("regcheck:invalid"))
        self.msg.chat.type = "group"
        self.assertIn("личный чат", await self.check(data))
        self.msg.chat.type = "private"
        self.msg.chat.id = 74
        self.assertIn("личный чат", await self.check(data))
        self.msg.from_user.id = 74
        self.assertIn("устарела", await self.check(data))

    async def test_editor_and_unavailable_store(self):
        with sqlite3.connect(partner.DB) as c:
            c.executemany("INSERT INTO site_text_override VALUES (?,?)",
                          [("ru.bot.registration_check", "Проверить"), ("ru.bot.registration_wait", "Ожидание")])
        button = (await self.invite())[1][0]
        self.assertEqual(button.text, "Проверить")
        self.assertEqual(await self.check(button.callback_data), "Ожидание")
        with patch.object(partner, "registration_status_text", side_effect=sqlite3.OperationalError), self.assertLogs():
            self.assertIn("Не удалось", await self.check(button.callback_data))

    async def test_mini_copy_and_art(self):
        rows = await self.invite()
        caption = self.msg.answer_photo.await_args.kwargs['caption']
        self.assertEqual(caption, "🚀 Добро пожаловать в РАКЕТКА50!\n\n"
                         "Проходимость наших сигналов для Aviator и Lucky Jet составляет более 80%, "
                         "а доступ к ним ты можешь получить прямо сейчас БЕСПЛАТНО 👇\n\n"
                         "1️⃣ Начни с регистрации в казино 1win. Введи промокод BIGROCKET и получи ULTRA-бонус 🎁")
        self.assertNotIn("Вернись в чат", caption)
        for game,key in partner.REGISTRATION_FIELDS.items():
            for value in [None, partner.OLD_MINI_HINT, "Мой текст"]:
                if value is not None:
                    with sqlite3.connect(partner.DB) as c:
                        c.execute("INSERT OR REPLACE INTO site_text_override VALUES (?,?)",(key,value))
                state = partner.stage(73,game)
                self.assertEqual(state['art'],'welcome')
                self.assertIn("У каждого раунда "+("Lucky Jet" if game=="luckyjet" else "Aviator")+" своя история.",state['text'])
                hint = state['text'].split('\n\n')[-1]
                self.assertEqual(hint, "Мой текст" if value=="Мой текст" else partner.REGISTRATION_HINT)
                for removed in ['Вернись в чат','20 $','18+','1️⃣','2️⃣']:
                    self.assertNotIn(removed,state['text'])
        click = rows[1][0].callback_data.split(':')[1]
        self.assertTrue(partner.conversion(click,'registration'))
        self.assertEqual(partner.stage(73)['art'],'registration')
        self.assertTrue(partner.conversion(click,'first_deposit','5','USD'))
        self.assertEqual(partner.stage(73)['art'],'deposit')
        self.assertFalse(partner.has_access(73))

    async def test_saved_promos(self):
        with sqlite3.connect(partner.DB) as db:
            db.executemany("INSERT INTO site_text_override VALUES (?,?)", [
                ("ru.bot.welcome_registration", "Введи промокод «RAKETKA50» 🎁"),
                ("ru.bot.recover_ready", "Промокод: RAKETKA50"),
                (partner.REGISTRATION_FIELDS["aviator"], "Промокод RAKETKA50"),
            ])
        await self.invite()
        caption = self.msg.answer_photo.await_args.kwargs["caption"]
        self.assertIn("Введи промокод «BIGROCKET» 🎁", caption)
        self.assertEqual(partner.bot_text("recover_ready"), "Промокод: BIGROCKET")
        self.assertIn("Промокод BIGROCKET", partner.stage(73,"aviator")["text"])
        self.assertEqual(partner.promo_copy("РАКЕТКА50 @RAKETKA50 /raketka50/"), "РАКЕТКА50 @RAKETKA50 /raketka50/")
