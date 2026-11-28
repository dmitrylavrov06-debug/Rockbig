import asyncio,os
from aiogram import Bot,Dispatcher,F
from aiogram.filters import CommandStart
from aiogram.types import Message,InlineKeyboardMarkup,InlineKeyboardButton,WebAppInfo,ReplyKeyboardMarkup,KeyboardButton,ForceReply
async def main():
 bot=Bot(os.environ['BOT_TOKEN']); dp=Dispatcher()
 from aiogram.filters import Command
 menu=ReplyKeyboardMarkup(keyboard=[
  [KeyboardButton(text="🚀 Открыть приложение",style="success")],
  [KeyboardButton(text="🎧 Поддержка",style="primary"),KeyboardButton(text="🏠 Главное меню",style="danger")]
 ],resize_keyboard=True,is_persistent=True)
 prompt="🎧 Напишите текст обращения ответом на это сообщение. Не отправляйте пароли, коды или данные карт."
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
   if await send_invitation(m, persistent_menu=menu):
    return
  await m.answer('GOLDEN KEF — демонстрационная аналитика. Не прогнозирует исход игры.',reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text='Открыть приложение',web_app=WebAppInfo(url='https://'+os.environ['DOMAIN']))]]))
 import support
 from aiogram.exceptions import TelegramForbiddenError, TelegramBadRequest
 @dp.message(F.text == "🚀 Открыть приложение")
 async def open_app(m:Message):
  if m.chat.type == "private":
   await m.answer("Открыть GOLDEN KEF",reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🚀 Открыть приложение",web_app=WebAppInfo(url="https://"+os.environ["DOMAIN"]))]]))
 @dp.message(F.text == "🏠 Главное меню")
 async def home(m:Message):
  if m.chat.type != "private":
   return
  from admin_history import send_invitation
  await send_invitation(m)
 @dp.message(F.text == "🎧 Поддержка")
 async def support_button(m:Message):
  if m.chat.type == "private":
   await m.answer("🎧 Центр поддержки",reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="Открыть поддержку",web_app=WebAppInfo(url="https://"+os.environ["DOMAIN"]+"/support"))]]))
 @dp.message(F.reply_to_message.text == prompt, F.text)
 async def support_reply(m:Message):
  if m.chat.type != "private" or not m.from_user or m.reply_to_message.from_user.id != bot.id:
   return
  body=m.text.strip()
  if not body or len(body)>1200:
   await m.answer("Введите от 1 до 1200 символов.",reply_markup=menu)
   return
  ticket=await asyncio.to_thread(support.submit,m.from_user.id,body)
  await m.answer(f"Обращение №{ticket} принято. Ответ придёт сюда." if ticket else "Лимит обращений: 5 в час. Попробуйте позже.",reply_markup=menu)
 @dp.message(Command("support"))
 async def helpdesk(m:Message):
  if m.chat.type != "private" or not m.from_user:
   return
  body=(m.text or "").partition(" ")[2].strip()
  if not body or len(body)>1200:
   await m.answer("🎧 Поддержка\nОтправьте /support и текст обращения (до 1200 символов). Не отправляйте пароли, коды или данные карт.")
   return
  ticket=await asyncio.to_thread(support.submit,m.from_user.id,body)
  await m.answer(f"Обращение №{ticket} принято. Ответ придёт сюда." if ticket else "Лимит обращений: 5 в час. Попробуйте позже.")
 async def deliver():
  while True:
   try:
    for mid,ticket,uid in await asyncio.to_thread(support.web_pending,"admin"):
     if not await asyncio.to_thread(support.web_claim,mid):
      continue
     try:
      await bot.send_message(uid,f"🎧 Новый ответ поддержки · №{ticket}",reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="Открыть чат",web_app=WebAppInfo(url="https://"+os.environ["DOMAIN"]+"/support?ticket="+str(ticket)))]]))
     except (TelegramForbiddenError,TelegramBadRequest):
      await asyncio.to_thread(support.web_mark,mid,-1)
     except Exception:
      await asyncio.to_thread(support.web_mark,mid,-2)
     else:
      await asyncio.to_thread(support.web_mark,mid,1)
    for ticket,uid,body in await asyncio.to_thread(support.pending,"reply"): 
     try:
      await bot.send_message(uid,f"🎧 Ответ поддержки · №{ticket}\n\n{body}")
     except (TelegramForbiddenError,TelegramBadRequest):
      await asyncio.to_thread(support.mark,ticket,"reply",-1)
     else:
      await asyncio.to_thread(support.mark,ticket,"reply")
   except Exception as exc:
    logging.warning("Support delivery error: %s",type(exc).__name__)
   await asyncio.sleep(5)
 from admin_history import install
 install(dp, bot)
 task=asyncio.create_task(deliver())
 try:
  await dp.start_polling(bot)
 finally:
  task.cancel()
asyncio.run(main())
