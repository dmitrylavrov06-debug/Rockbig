import asyncio
import json
import logging
import os
import re
import secrets
import sqlite3
import time
from importlib.util import find_spec
from pathlib import Path
from urllib.parse import urlsplit

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError, TelegramRetryAfter
from aiogram.filters import Command
from aiogram.types import FSInputFile, InputMediaPhoto, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo

import partner

router = Router()
directory = Path("/var/lib/luckyjet-admin")
mirror = directory / "game-url.txt"
state_file = directory / "monitor.json"
snapshot = Path("/var/lib/luckyjet-history/latest.json")
admin_id = int(os.environ["ADMIN_ID"])
pending = {}
tasks = set()


def keyboard(label, action):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=label, callback_data=action)]
    ])


def menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🌐 Управление сайтом", web_app=WebAppInfo(url="https://"+os.environ["DOMAIN"]+"/admin?section=site"))],
        [InlineKeyboardButton(text="✏️ Тексты сайта и бота", web_app=WebAppInfo(url="https://"+os.environ["DOMAIN"]+"/admin?section=texts"))],
        [InlineKeyboardButton(text="Активные пользователи", callback_data="aud:list:0")],
        [InlineKeyboardButton(text="Рассылка активным", callback_data="aud:compose")],
        [InlineKeyboardButton(text="Найти пользователя", callback_data="wallet:search")],
        [InlineKeyboardButton(text="Заменить зеркало", callback_data="lj:replace")],
        [InlineKeyboardButton(text="Партнёрская ссылка", callback_data="lj:partner")],
        [InlineKeyboardButton(text="Воронка по источникам", callback_data="src:page:0")],
        [InlineKeyboardButton(text="Создать метку", callback_data="src:new")]
    ])


def admin_message(message):
    return (message.chat.type == "private" and message.from_user
            and message.from_user.id == admin_id)


def atomic_write(path, content, mode):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(content, encoding="utf-8")
    tmp.chmod(mode)
    tmp.replace(path)


def validate_url(text):
    if len(text) > 2048 or any(c.isspace() or ord(c) < 32 for c in text) or "\\" in text:
        return None
    try:
        u = urlsplit(text)
        host = u.hostname or ""
        if (u.scheme != "https" or u.username is not None or u.password is not None
                or u.port not in (None, 443) or u.fragment
                or not re.fullmatch(r"(?:[a-z0-9-]+\.)+[a-z]{2,63}", host)
                or u.path.rstrip("/") != "/en/casino/play/v_1wingames:luckyjet"):
            return None
    except ValueError:
        return None
    return host


@router.message(Command("balance"))
async def own_balance(message):
    if message.chat.type == "private" and message.from_user:
        account = partner.find_account(str(message.from_user.id))
        await message.answer("Внутренний баланс бота: " + partner.usd(account[4] if account else 0))


@router.callback_query(F.data.startswith("wallet:"))
async def wallet_action(callback):
    if callback.from_user.id != admin_id or callback.message.chat.type != "private":
        await callback.answer("Только для администратора.", show_alert=True)
        return
    action = callback.data.split(":")
    if action == ["wallet", "search"]:
        pending.clear()
        pending["account_search"] = True
        await callback.answer()
        await callback.message.answer("Введи Telegram ID, sub1 или ссылку с sub1. Отмена — /admin.")
    elif len(action) == 3 and action[1] in ("amount", "debit"):
        pending.clear()
        pending["account_uid"] = int(action[2])
        pending["debit"] = action[1] == "debit"
        await callback.answer()
        await callback.message.answer(f"Telegram ID {action[2]}. Сколько USD {'списать' if action[1]=='debit' else 'начислить'}? Отмена — /admin.")
    elif len(action) == 3 and action[1] == "confirm":
        credit = pending.get("credit")
        if not credit or credit[2] != action[2]:
            await callback.answer("Подтверждение уже использовано или отменено.", show_alert=True)
            return
        uid, cents, token, debit = credit
        try:
            balance = (partner.debit_balance if debit else partner.add_credit)(uid, cents, token, admin_id)
        except ValueError as error:
            pending.clear()
            await callback.answer(str(error), show_alert=True)
            return
        operation = "Списано" if debit else "Начислено"
        pending.clear()
        await callback.answer(operation)
        await callback.message.answer(f"Telegram ID {uid} · {operation} {partner.usd(cents)}. "
                                      f"Внутренний баланс: {partner.usd(balance)}.", reply_markup=menu())


@router.message(lambda m: admin_message(m) and pending.get("account_search") and m.text and not m.text.startswith("/"))
async def find_wallet(message):
    account = partner.find_account(message.text)
    if not account:
        await message.answer("Пользователь не найден. Проверь Telegram ID или sub1 и попробуй ещё раз.")
        return
    pending.clear()
    await account_card(message, account)


async def account_card(message, account):
    uid, active, registered, deposits, balance = account
    name = partner.profile_name(uid) or "Пользователь Telegram"
    await message.answer(f"{name}\nTelegram ID: {uid}\nРегистрация: {'подтверждена' if registered else 'ожидается'}"
                         f"\nДоступ: {'открыт' if active else 'закрыт'}\nПартнёрские депозиты: {deposits:.2f} $"
                         f"\nВнутренний баланс: {partner.usd(balance)}",
                         reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                             [InlineKeyboardButton(text="Начислить баланс", callback_data=f"wallet:amount:{uid}")],
                             [InlineKeyboardButton(text="Списать баланс", callback_data=f"wallet:debit:{uid}")],
                             [InlineKeyboardButton(text="Закрыть доступ" if active else "Открыть доступ",
                                                   callback_data=f"aud:access:{uid}:{int(not active)}")],
                             [InlineKeyboardButton(text="Активные пользователи", callback_data="aud:list:0")]
                         ]))


@router.message(lambda m: admin_message(m) and pending.get("account_uid") and m.text and not m.text.startswith("/"))
async def prepare_credit(message):
    amount = message.text.strip().replace(",", ".")
    if not re.fullmatch(r"[0-9]{1,9}(?:\.[0-9]{1,2})?", amount):
        await message.answer("Введи положительную сумму в USD с точностью до цента, например 12,50.")
        return
    dollars, _, fraction = amount.partition(".")
    cents = int(dollars) * 100 + int(fraction.ljust(2, "0"))
    if not cents:
        await message.answer("Сумма должна быть больше нуля.")
        return
    uid = pending.pop("account_uid")
    token = secrets.token_hex(12)
    debit = pending.pop("debit", False)
    operation = "Списать" if debit else "Начислить"
    details = ""
    if debit:
        account = partner.find_account(str(uid))
        if not account or account[4] < cents:
            await message.answer("Сумма превышает остаток. Открой карточку и выбери другую сумму.")
            return
        remaining = account[4] - cents
        details = f" Остаток составит {partner.usd(remaining)}."
        if remaining < 2000:
            details += " Доступ к сигналам будет закрыт."
    pending["credit"] = (uid, cents, token, debit)
    await message.answer(f"{operation} {partner.usd(cents)}? Telegram ID {uid}.{details} Отмена — /admin.",
                         reply_markup=keyboard("Подтвердить " + ("списание" if debit else "начисление"), "wallet:confirm:" + token))


@router.callback_query(F.data.startswith("aud:"))
async def manage_audience(callback):
    if callback.from_user.id != admin_id or callback.message.chat.type != "private":
        await callback.answer("Только для администратора.", show_alert=True)
        return
    parts = callback.data.split(":")
    action = parts[1]
    message = callback.message
    if action == "confirm":
        draft = pending.get("audience_confirm")
        if not draft or draft[0] != parts[2]:
            await callback.answer("Подтверждение уже использовано или отменено.", show_alert=True)
            return
        _, operation, args = draft
        if operation == "broadcast":
            count = partner.queue_broadcast(*args)
            result = f"Рассылка поставлена в очередь. Получателей: {count}."
        else:
            uid, enabled = args
            partner.set_access(uid, enabled)
            result = f"Доступ для {uid} {'открыт' if enabled else 'закрыт'}."
        pending.clear()
        await callback.answer()
        await message.answer(result, reply_markup=menu())
        return
    pending.clear()
    if action == "list":
        total, page, ids = partner.active_page(int(parts[2]))
        await callback.answer()
        rows = []
        lookup = True
        for uid in ids:
            label = partner.profile_name(uid)
            if not label and lookup:
                try:
                    chat = await callback.bot.get_chat(uid)
                    name = " ".join(x for x in (chat.first_name, chat.last_name) if x)
                    partner.remember_profile(uid, name, chat.username)
                    label = partner.profile_label(name, chat.username)
                except TelegramRetryAfter:
                    lookup = False
                except (TelegramForbiddenError, TelegramBadRequest):
                    pass
            rows.append([InlineKeyboardButton(text=label or "Имя недоступно", callback_data=f"aud:card:{uid}")])
        nav = []
        if page:
            nav.append(InlineKeyboardButton(text="← Назад", callback_data=f"aud:list:{page-1}"))
        if (page+1)*10 < total:
            nav.append(InlineKeyboardButton(text="Далее →", callback_data=f"aud:list:{page+1}"))
        if nav:
            rows.append(nav)
        if ids:
            rows.append([InlineKeyboardButton(text="Рассылка всем активным", callback_data="aud:compose")])
        await message.answer(f"Активные пользователи: {total}" + (f" · Страница {page+1} из {(total+9)//10}" if ids else ""),
                             reply_markup=InlineKeyboardMarkup(inline_keyboard=rows) if rows else menu())
    elif action == "card":
        account = partner.find_account(parts[2])
        await callback.answer()
        if account:
            await account_card(message, account)
        else:
            await message.answer("Пользователь не найден.")
    elif action == "access":
        uid, enabled = int(parts[2]), bool(int(parts[3]))
        token = secrets.token_hex(8)
        pending["audience_confirm"] = (token, "access", (uid, enabled))
        await callback.answer()
        await message.answer(f"{'Открыть' if enabled else 'Закрыть'} доступ для Telegram ID {uid}? Отмена — /admin.",
                             reply_markup=keyboard("Подтвердить", "aud:confirm:"+token))
    elif action == "compose":
        pending["broadcast_text"] = True
        await callback.answer()
        await message.answer("Введи текст для пользователей с открытым доступом. Затем появится предпросмотр. Отмена — /admin.")


@router.message(lambda m: admin_message(m) and pending.get("broadcast_text") and m.text and not m.text.startswith("/"))
async def preview_broadcast(message):
    text = message.text.strip()
    if not text:
        await message.answer("Введи текст рассылки.")
        return
    ids = partner.active_ids()
    pending.clear()
    if not ids:
        await message.answer("Пользователей с открытым доступом пока нет.", reply_markup=menu())
        return
    token = secrets.token_hex(8)
    pending["audience_confirm"] = (token, "broadcast", (ids, text))
    await message.answer(text, parse_mode=None, disable_web_page_preview=True)
    await message.answer(f"Это предпросмотр. Получателей: {len(ids)}. Отмена — /admin.",
                         reply_markup=keyboard("Отправить рассылку", "aud:confirm:"+token))


@router.message(Command("postbacks"))
async def show_postbacks(message):
    if not admin_message(message):
        return
    base = "https://" + os.environ["DOMAIN"] + "/api/partner/postback/"
    for event, label in (("registration", "Регистрация"), ("first_deposit", "Первый депозит"),
                         ("repeat_deposit", "Повторный депозит")):
        url = base + event + "?key=" + partner.postback_token(event) + "&sub1={sub1}"
        if event != "registration":
            url += "&amount={amount}"
        if event == "repeat_deposit":
            url += "&transaction_id={transaction_id}"
        await message.answer(label + "\n" + url, disable_web_page_preview=True)


@router.message(Command("admin"))
async def admin_menu(message):
    if not admin_message(message):
        return
    pending.clear()
    host = urlsplit(mirror.read_text().strip()).hostname
    url, clicks = partner.status()
    await message.answer(f"Зеркало сборщика: {host}\nПартнёрская ссылка: {url or 'не задана'}"
                         f"\nПереходов за всё время: {clicks}", reply_markup=menu(),
                         disable_web_page_preview=True)


@router.callback_query(F.data == "lj:partner")
async def edit_partner(callback):
    if callback.from_user.id != admin_id or callback.message.chat.type != "private":
        await callback.answer("Только для администратора.", show_alert=True)
        return
    pending.clear()
    pending["partner"] = True
    await callback.answer()
    await callback.message.answer("Отправь партнёрскую HTTPS-ссылку. Отмена — /admin.")


@router.message(lambda m: admin_message(m) and pending.get("partner")
                and m.text and not m.text.startswith("/"))
async def save_partner(message):
    url = message.text.strip()
    if not partner.valid_url(url):
        await message.answer("Введи полный HTTPS-адрес без логина и пароля.")
        return
    partner.configure(url)
    pending.clear()
    await admin_menu(message)


@router.callback_query(F.data == "lj:replace")
async def replace(callback):
    if callback.from_user.id != admin_id or callback.message.chat.type != "private":
        await callback.answer("Только для администратора.", show_alert=True)
        return
    pending.clear()
    pending["waiting"] = True
    await callback.answer()
    await callback.message.answer(
        "Пришли полную HTTPS-ссылку на страницу Lucky Jet нового зеркала. "
        "Для отмены отправь /admin."
    )


@router.message(lambda m: admin_message(m) and pending.get("waiting")
                and m.text and not m.text.startswith("/"))
async def receive_url(message):
    url = message.text.strip()
    host = validate_url(url)
    if not host:
        await message.answer(
            "Нужна HTTPS-ссылка на страницу /en/casino/play/v_1wingames:luckyjet. "
            "Скопируй её из адресной строки. Параметры после ? допустимы."
        )
        return
    token = secrets.token_hex(6)
    pending.clear()
    pending.update(url=url, token=token)
    await message.answer(
        f"Переключить сборщик на {host}? Браузер перезапустится.",
        reply_markup=keyboard("Подтвердить замену", "lj:ok:" + token)
    )


@router.callback_query(F.data.startswith("lj:ok:"))
async def confirm(callback):
    if (callback.from_user.id != admin_id or callback.message.chat.type != "private"
            or callback.data.split(":")[-1] != pending.get("token")):
        await callback.answer("Подтверждение недействительно.", show_alert=True)
        return
    url = pending["url"]
    if mirror.read_text().strip() == url:
        pending.clear()
        await callback.answer("Эта ссылка уже установлена.", show_alert=True)
        return
    atomic_write(mirror, url + "\n", 0o644)
    pending.clear()
    await callback.answer("Ссылка сохранена.")
    await callback.message.answer(
        f"Новое зеркало: {urlsplit(url).hostname}. Проверить результаты можно через /history."
    )


def latest():
    try:
        rows = json.loads(snapshot.read_text())
        return str(rows[0][0]) if rows else None
    except (OSError, ValueError, TypeError, IndexError):
        return None


async def monitor(bot):
    try:
        state = json.loads(state_file.read_text())
    except (OSError, ValueError):
        state = {"round": latest(), "since": time.time(), "alerted": False}

    while True:
        try:
            now = time.time()
            rid = latest()
            if rid and rid != state["round"]:
                if state["alerted"]:
                    await bot.send_message(admin_id, "✅ Запись восстановлена. Появился новый раунд.")
                state.update(round=rid, since=now, alerted=False)
            elif now - state["since"] >= 900 and not state["alerted"]:
                await bot.send_message(
                    admin_id,
                    "⚠️ История Lucky Jet не обновляется. "
                    "За 15 минут сборщик не опубликовал ни одного нового реального раунда.",
                    reply_markup=menu()
                )
                state["alerted"] = True
            saved = json.dumps(state)
            if not state_file.exists() or state_file.read_text() != saved:
                atomic_write(state_file, saved, 0o600)
        except Exception:
            logging.exception("Ошибка мониторинга истории")
        await asyncio.sleep(30)


def app_button(label):
    return InlineKeyboardButton(text=label, web_app=WebAppInfo(url="https://" + os.environ["DOMAIN"]))


def banner(stage):
    return FSInputFile(Path(__file__).resolve().parent / "assets" / "onboarding" / f"{stage}.jpg")


async def send_invitation(message, persistent_menu=None):
    partner.remember_profile(message.from_user.id, message.from_user.full_name, message.from_user.username)
    uid = message.from_user.id
    offer = partner.invitation(uid, include_click=True)
    if offer:
        text, label, url, click_id = offer
        stage = "welcome" if text == partner.stage_text(False, 0, False) else "deposit"
        text = partner.render_bot_stage_copy(text)
        label = partner.bot_text("partner_register" if label == "🚀 Зарегистрироваться" else "partner_account")
        rows = [[InlineKeyboardButton(text=label, url=url)]]
        if stage == "welcome":
            rows.append([registration_check_button(click_id)])
        add_recovery_button(rows, uid, click_id)
    else:
        account = partner.find_account(str(uid))
        if not account or not account[1]:
            text = "GOLDEN KEF — демонстрационная аналитика. Не прогнозирует исход игры."
            if persistent_menu is not None:
                await message.answer("👇", reply_markup=persistent_menu)
            await message.answer_photo(banner("welcome"),
                                       caption=text,
                                       reply_markup=InlineKeyboardMarkup(inline_keyboard=[[app_button(partner.bot_text("app_button"))]]))
            return True
        stage = "access"
        text = partner.bot_text("access_return") + " Сигнал модели и последние раунды уже на одном экране. Исход раунда заранее неизвестен."
        rows = [[app_button(partner.bot_text("access_button"))]]
    if persistent_menu is not None:
        await message.answer("👇", reply_markup=persistent_menu)
    await message.answer_photo(banner(stage), caption=text, reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))
    return True


def registration_check_button(click_id):
    return InlineKeyboardButton(text=partner.bot_text("registration_check"),
                                callback_data="regcheck:" + click_id)


@router.callback_query(F.data.startswith("regcheck:"))
async def check_registration(callback):
    message = callback.message
    uid = callback.from_user.id
    if not message or message.chat.type != "private" or message.chat.id != uid:
        await callback.answer("Открой личный чат с ботом.", show_alert=True)
        return
    click_id = callback.data.partition(":")[2]
    if not re.fullmatch(r"[0-9a-f]{32}", click_id):
        await callback.answer("Кнопка устарела. Отправь /start.", show_alert=True)
        return
    try:
        text = await asyncio.to_thread(partner.registration_status_text, uid, click_id)
    except (sqlite3.Error, OSError):
        logging.exception("Не удалось проверить статус регистрации")
        text = "Не удалось проверить статус. Попробуй ещё раз чуть позже."
    await callback.answer(text, show_alert=True, cache_time=0)


def add_recovery_button(rows, uid, click_id):
    label = partner.recovery_button_label(uid, click_id)
    if label:
        rows.append([InlineKeyboardButton(text=label, callback_data="recover:ask:" + click_id)])


@router.callback_query(F.data.startswith("recover:"))
async def recover_account(callback):
    if not callback.message or callback.message.chat.type != "private" or callback.message.chat.id != callback.from_user.id:
        await callback.answer("Открой личный чат с ботом.", show_alert=True)
        return
    uid = callback.from_user.id
    _, action, value = callback.data.split(":", 2)
    if action == "ask":
        token = partner.request_registration_reset(uid, value)
        if not token:
            await callback.answer(partner.bot_text("recover_stale"), show_alert=True)
            return
        await callback.answer()
        rows = [[InlineKeyboardButton(text=partner.bot_text("recover_back"), callback_data="recover:yes:" + token)],
                [InlineKeyboardButton(text=partner.bot_text("recover_keep"), callback_data="recover:no:" + token)]]
        await callback.message.answer("Вернуться к регистрации? Бот выдаст новую ссылку. "
                                      "После подтверждения сумма, учтённая для доступа, обнулится. На новом аккаунте отсчёт начнётся с 0 $. Пополнения по старой ссылке больше не будут засчитываться.",
                                      reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))
        return
    if action not in ("yes", "no"):
        await callback.answer()
        return
    result = partner.resolve_registration_reset(uid, value, action == "yes", include_click=True)
    if not result:
        await callback.answer("Этот запрос уже неактуален. Открой /start.", show_alert=True)
        return
    await callback.answer()
    if action == "no":
        await callback.message.edit_text("Текущий аккаунт сохранён. Можно продолжить пополнение по прежней ссылке.")
    else:
        url, click_id = result
        rows = [[InlineKeyboardButton(text=partner.bot_text("partner_register"), url=url)],
                [registration_check_button(click_id)]]
        caption = ("Новая ссылка готова. Зарегистрируйся по кнопке ниже. "
                   "Когда партнёр подтвердит регистрацию, я напишу сюда.")
        await callback.message.edit_media(InputMediaPhoto(media=banner("registration"), caption=caption),
                                          reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))


def notice_keyboard(action, uid):
    if action == "signals":
        button = app_button(partner.bot_text("access_button"))
    elif action:
        url, _ = partner.status()
        account = partner.find_account(str(uid))
        if not partner.valid_url(url) or not account or account[1]:
            return None
        button = InlineKeyboardButton(text=partner.bot_text("partner_account"), url=partner.tracked_url(url, action))
    else:
        return None
    rows = [[button]]
    if action != "signals":
        add_recovery_button(rows, uid, action)
    return InlineKeyboardMarkup(inline_keyboard=rows)


async def send_partner_notices(bot):
    while True:
        try:
            notice = partner.next_notice()
            if not notice:
                await asyncio.sleep(2)
                continue
            notice_id, uid, text, action = notice
            try:
                if action == "broadcast":
                    if partner.has_access(uid):
                        await bot.send_message(uid, text, parse_mode=None, disable_web_page_preview=True)
                        await asyncio.sleep(0.05)
                else:
                    keyboard = notice_keyboard(action, uid)
                    if action == "signals":
                        stage = "access"
                    elif text.startswith("✅ Регистрация подтверждена!"):
                        stage = "registration"
                    elif action:
                        stage = "deposit"
                    else:
                        stage = None
                    text = partner.render_bot_stage_copy(text)
                    if stage:
                        await bot.send_photo(uid, banner(stage), caption=text, reply_markup=keyboard)
                    else:
                        await bot.send_message(uid, text, reply_markup=keyboard)
            except TelegramBadRequest:
                logging.warning("Telegram отклонил сообщение для %s", uid)
                partner.finish_notice(notice_id, 0 if action == "broadcast" else 60)
            except TelegramForbiddenError:
                partner.finish_notice(notice_id)
            except TelegramRetryAfter as error:
                partner.finish_notice(notice_id, max(1, error.retry_after))
                await asyncio.sleep(max(1, error.retry_after))
            except Exception:
                logging.exception("Ошибка отправки уведомления о регистрации или пополнении")
                partner.finish_notice(notice_id, 60)
            else:
                partner.finish_notice(notice_id)
        except Exception:
            logging.exception("Ошибка обработки уведомлений")
            await asyncio.sleep(5)


def install(dp, bot):
    dp.include_router(router)
    for worker in (monitor, send_partner_notices):
        task = asyncio.create_task(worker(bot))
        tasks.add(task)
        task.add_done_callback(tasks.discard)

@router.callback_query(F.data.startswith("src:"))
async def sources(callback):
    if callback.from_user.id != admin_id or callback.message.chat.type != "private":
        await callback.answer("Только для администратора.", show_alert=True)
        return
    await callback.answer()
    pending.clear()
    if callback.data == "src:new":
        pending["source"] = True
        await callback.message.answer("Введи метку источника, например channel_a. Отмена — /admin.")
        return
    page = int(callback.data.split(":")[-1])
    rows = partner.report(page)
    lines = ["Уникальные пользователи по первому источнику",
             "Старт → Web App → переход → регистрация → первый депозит"]
    for tag, *counts in rows[:10]:
        lines.append(tag + ": " + " → ".join(str(int(n)) for n in counts))
    buttons = []
    if page:
        buttons.append(InlineKeyboardButton(text="Назад", callback_data=f"src:page:{page-1}"))
    if len(rows)>10:
        buttons.append(InlineKeyboardButton(text="Далее", callback_data=f"src:page:{page+1}"))
    await callback.message.answer("\n".join(lines), reply_markup=InlineKeyboardMarkup(inline_keyboard=[buttons]) if buttons else None)


@router.message(lambda m: admin_message(m) and pending.get("source") and m.text and not m.text.startswith("/"))
async def new_source(message):
    tag = message.text.strip()
    try:
        partner.create_source(tag)
    except ValueError:
        await message.answer("Используй от 1 до 60 латинских букв, цифр, знаков - или _.")
        return
    username = (await message.bot.get_me()).username
    pending.clear()
    await message.answer(f"https://t.me/{username}?start={tag}", disable_web_page_preview=True)
