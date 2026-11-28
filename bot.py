import asyncio,os
from aiogram import Bot,Dispatcher
from aiogram.filters import CommandStart
from aiogram.types import Message,InlineKeyboardMarkup,InlineKeyboardButton,WebAppInfo
async def main():
 bot=Bot(os.environ['BOT_TOKEN']); dp=Dispatcher()
 from aiogram.filters import Command
 from contextlib import closing
 from pathlib import Path
 import json
 import logging
 import sqlite3

 @dp.message(Command("history"))
 async def history(message):
     if message.chat.type != "private" or message.from_user is None:
         await message.answer("Откройте личный чат с ботом и отправьте /history.")
         return

     try:
         with closing(sqlite3.connect("file:/opt/luckyjet/data.db?mode=ro", uri=True)) as db:
             allowed = db.execute(
                 "SELECT 1 FROM users WHERE id = ? AND active = 1",
                 (message.from_user.id,)
             ).fetchone()
         if allowed is None:
             await message.answer("История доступна после активации доступа.")
             return

         rows = json.loads(Path("/var/lib/luckyjet-history/latest.json").read_text())
         values = " · ".join(f"{value:.2f}×" for _, value in rows)
     except (sqlite3.Error, OSError, ValueError, TypeError):
         logging.exception("Ошибка чтения истории Lucky Jet")
         await message.answer("Не удалось загрузить историю. Попробуйте позже.")
         return

     if values:
         await message.answer("Последние записанные раунды Lucky Jet\n" + values)
     else:
         await message.answer("В истории пока нет завершённых раундов.")

 @dp.message(CommandStart())
 async def start(m:Message):
  import partner
  if m.chat.type == "private":
   partner.visit(m.from_user.id, start_tag=(m.text or "").partition(" ")[2].strip())
   from admin_history import send_invitation
   if await send_invitation(m):
    return
  await m.answer('GOLDEN KEF — демонстрационная аналитика. Не прогнозирует исход игры.',reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text='Открыть приложение',web_app=WebAppInfo(url='https://'+os.environ['DOMAIN']))]]))
 from admin_history import install
 install(dp, bot)
 await dp.start_polling(bot)
asyncio.run(main())
