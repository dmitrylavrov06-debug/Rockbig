import asyncio,os
from aiogram import Bot,Dispatcher,F
from aiogram.filters import CommandStart
from partner import bot_text, bot_menu_matches, aviator_bot_summary
from aiogram.types import Message,InlineKeyboardMarkup,InlineKeyboardButton,WebAppInfo,ReplyKeyboardMarkup,KeyboardButton,ForceReply
async def main():
 bot=Bot(os.environ['BOT_TOKEN']); dp=Dispatcher()
 from aiogram.filters import Command
 def menu():
  return ReplyKeyboardMarkup(keyboard=[
   [KeyboardButton(text=bot_text("menu_app"),style="success")],
   [KeyboardButton(text=bot_text("menu_aviator"))],
   [KeyboardButton(text=bot_text("menu_support"),style="primary"),KeyboardButton(text=bot_text("menu_home"),style="danger")]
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
         await message.answer(bot_text("history_private"))
         return

     try:
         with closing(sqlite3.connect("file:/var/lib/raketka50/data.db?mode=ro", uri=True)) as db:
             allowed = db.execute(
                 "SELECT 1 FROM users WHERE id = ? AND active = 1",
                 (message.from_user.id,)
             ).fetchone()
         if allowed is None:
             await message.answer(bot_text("history_locked"))
             return

         rows = json.loads(Path("/var/lib/luckyjet-history/latest.json").read_text())
         values = " · ".join(f"{value:.2f}×" for _, value in rows)
     except (sqlite3.Error, OSError, ValueError, TypeError):
         logging.exception("Ошибка чтения истории Lucky Jet")
         await message.answer(bot_text("history_error"))
         return

     if values:
         await message.answer((bot_text("history_title")+"\n") + values)
     else:
         await message.answer(bot_text("history_empty"))

 @dp.message(CommandStart())
 async def start(m:Message):
  import partner
  if m.chat.type == "private":
   partner.visit(m.from_user.id, start_tag=(m.text or "").partition(" ")[2].strip())
   from admin_history import send_invitation
   if await send_invitation(m, persistent_menu=menu()):
    return
  await m.answer('РАКЕТКА50 — демонстрационная аналитика. Не прогнозирует исход игры.',reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=bot_text('app_button'),web_app=WebAppInfo(url='https://'+os.environ['DOMAIN']+'/raketka50/'))]]))
 import support
 from aiogram.exceptions import TelegramForbiddenError, TelegramBadRequest
 @dp.message(lambda m: bot_menu_matches("menu_app",m.text))
 async def open_app(m:Message):
  if m.chat.type == "private":
   await m.answer(bot_text("app_message"),reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=bot_text("menu_app"),web_app=WebAppInfo(url="https://"+os.environ["DOMAIN"]+"/raketka50/"))]]))
 @dp.message(Command("aviator"))
 @dp.message(lambda m: bot_menu_matches("menu_aviator",m.text))
 async def open_aviator(m:Message):
  if m.chat.type != "private" or m.from_user is None:
   return
  await m.answer(bot_text("app_message"),reply_markup=InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text=bot_text("menu_aviator"),web_app=WebAppInfo(url="https://"+os.environ["DOMAIN"]+"/raketka50/"+"?game=aviator"))]
  ]))

 @dp.callback_query(F.data == "aviator:refresh")
 async def refresh_aviator(c):
  if c.message is None or c.message.chat.type != "private":
   await c.answer()
   return
  summary=await asyncio.to_thread(aviator_bot_summary)
  if summary != getattr(c.message,"text",None):
   await c.message.edit_text(summary,reply_markup=c.message.reply_markup)
  await c.answer("Обновлено")

 @dp.message(lambda m: bot_menu_matches("menu_home",m.text))
 async def home(m:Message):
  if m.chat.type != "private":
   return
  from admin_history import send_invitation
  await send_invitation(m,persistent_menu=menu())
 @dp.message(lambda m: bot_menu_matches("menu_support",m.text))
 async def support_button(m:Message):
  if m.chat.type == "private":
   await m.answer(bot_text("support_title"),reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=bot_text("support_button"),web_app=WebAppInfo(url="https://"+os.environ["DOMAIN"]+"/raketka50/support"))]]))
 @dp.message(F.reply_to_message.text == prompt, F.text)
 async def support_reply(m:Message):
  if m.chat.type != "private" or not m.from_user or m.reply_to_message.from_user.id != bot.id:
   return
  body=m.text.strip()
  if not body or len(body)>1200:
   await m.answer(bot_text("support_length"),reply_markup=menu())
   return
  ticket=await asyncio.to_thread(support.submit,m.from_user.id,body)
  await m.answer(bot_text("support_received",ticket=ticket) if ticket else bot_text("support_limit"),reply_markup=menu())
 @dp.message(Command("support"))
 async def helpdesk(m:Message):
  if m.chat.type != "private" or not m.from_user:
   return
  if m.from_user.id==int(os.environ["ADMIN_ID"]):
   await m.answer(support.report("/support"),reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="Открыть чаты",web_app=WebAppInfo(url="https://"+os.environ["DOMAIN"]+"/raketka50/support/admin"))]]))
   return
  body=(m.text or "").partition(" ")[2].strip()
  if not body or len(body)>1200:
   await m.answer("🎧 Поддержка\nОтправьте /support и текст обращения (до 1200 символов). Не отправляйте пароли, коды или данные карт.")
   return
  ticket=await asyncio.to_thread(support.submit,m.from_user.id,body)
  await m.answer(bot_text("support_received",ticket=ticket) if ticket else bot_text("support_limit"))
 @dp.message(F.text.regexp(r"^/(ticket|reply|close)_"))
 async def ticket_cmd(m:Message):
  if m.chat.type=="private" and m.from_user.id==int(os.environ["ADMIN_ID"]):
   await m.answer(support.report(m.text) or "Проверьте команду.")
 async def deliver():
  while True:
   try:
    for mid,ticket,uid in await asyncio.to_thread(support.web_pending,"admin"):
     if not await asyncio.to_thread(support.web_claim,mid):
      continue
     try:
      await bot.send_message(uid,bot_text("support_new_reply",ticket=ticket),reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=bot_text("support_chat"),web_app=WebAppInfo(url="https://"+os.environ["DOMAIN"]+"/raketka50/support?ticket="+str(ticket)))]]))
     except (TelegramForbiddenError,TelegramBadRequest):
      await asyncio.to_thread(support.web_mark,mid,-1)
     except Exception:
      await asyncio.to_thread(support.web_mark,mid,-2)
     else:
      await asyncio.to_thread(support.web_mark,mid,1)
    for ticket,uid,body in await asyncio.to_thread(support.pending,"reply"): 
     try:
      await bot.send_message(uid,bot_text("support_reply_title",ticket=ticket)+"\n\n"+body)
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
