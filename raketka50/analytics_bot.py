"""Private Telegram reporting bot for РАКЕТКА50."""
import json
import logging
import os
import re
import sqlite3
import time
from contextlib import closing
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

import partner
import server_health

import support

KYIV = ZoneInfo("Europe/Kyiv")
LABELS = {"start": "Перешёл в бота (/start)", "registration": "Зарегистрирован",
          "first_deposit": "Первый депозит", "repeat_deposit": "Повторный депозит",
          "credit": "Начисление админом", "debit": "Списание админом", "reset": "Смена аккаунта"}
MENU = {"keyboard": [["📊 Статистика", "📋 Журнал"], ["👥 Пользователи", "🔎 Поиск"],
                     ["📡 Эфир", "📵 Выключить эфир"], ["🛡 Сервер", "💻 Ресурсы"], ["💾 Копии", "🔄 Перезапуски"], ["⚠️ Ошибки", "🎧 Поддержка"], ["💬 Чат поддержки", "⚙️ Панель управления"]], "resize_keyboard": True}
PAGE = 12


def database():
    conn = sqlite3.connect(f"file:{partner.DB}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    conn.execute("BEGIN")
    return conn


def percent(n, base):
    return f"{100*n/base:.1f}%" if base else "—"


def summary(c):
    rows = c.execute("""WITH ids AS (SELECT id uid FROM users UNION SELECT uid FROM acquisition),
        registered AS (SELECT uid FROM acquisition WHERE registered=1 UNION SELECT uid FROM previous_first_deposits UNION SELECT uid FROM user_events WHERE kind='registration'
          UNION SELECT uid FROM access_resets),
        payers AS (SELECT uid FROM first_deposit_receipts UNION SELECT uid FROM previous_first_deposits
          UNION SELECT uid FROM repeat_deposits UNION SELECT uid FROM acquisition WHERE deposited=1)
        SELECT ids.uid, COALESCE(started,0), registered.uid IS NOT NULL, payers.uid IS NOT NULL,
        COALESCE(active,0),COALESCE(tag,'direct') FROM ids LEFT JOIN users ON users.id=ids.uid
        LEFT JOIN acquisition USING(uid) LEFT JOIN registered USING(uid) LEFT JOIN payers USING(uid)""").fetchall()
    users = len(rows)
    starts = sum(r[1] for r in rows)
    regs = sum(r[2] for r in rows)
    payers = sum(r[3] for r in rows)
    started_regs = sum(r[1] and r[2] for r in rows)
    reg_payers = sum(r[2] and r[3] for r in rows)
    active = sum(r[4] for r in rows)
    balances = sum(partner.credit_balance(c,r[0]) for r in rows)
    payments = c.execute("""SELECT amount FROM first_deposit_receipts WHERE currency='USD' AND amount IS NOT NULL
        UNION ALL SELECT amount FROM previous_first_deposits WHERE currency='USD' AND amount IS NOT NULL""")
    amounts = [Decimal(r[0]) for r in payments]
    repeats, repeat_cents = c.execute("SELECT count(*),coalesce(sum(cents),0) FROM repeat_deposits").fetchone()
    total = sum(amounts,Decimal(0))+Decimal(repeat_cents)/100
    count = len(amounts)+repeats
    credits, debits = c.execute("""SELECT (SELECT coalesce(sum(cents),0) FROM admin_credits),
        (SELECT coalesce(sum(cents),0) FROM admin_debits)""").fetchone()
    sources = {}
    for r in rows:
        bucket = sources.setdefault(r[5],[0,0])
        bucket[0] += 1
        bucket[1] += r[3]
    top = sorted(sources.items(),key=lambda item:(-item[1][0],item[0]))[:5]
    recent = c.execute("""SELECT count(DISTINCT CASE WHEN kind='start' THEN uid END),
            count(DISTINCT CASE WHEN kind='registration' THEN uid END),
            count(DISTINCT CASE WHEN kind IN ('first_deposit','repeat_deposit') THEN uid END)
            FROM user_events WHERE at>=datetime('now','-24 hours')""").fetchone()
    avg = f"{total/count:.2f} $" if count else "—"
    return (f"📊 РАКЕТКА50 · за всё время\n\nПользователей: {users}\nНажали /start: {starts}"
            f"\nРегистрировались: {regs}\nС депозитом: {payers}\nДоступ открыт сейчас: {active}"
            f"\n\nСтарт → регистрация: {started_regs}/{starts} ({percent(started_regs,starts)})"
            f"\nРегистрация → депозит: {reg_payers}/{regs} ({percent(reg_payers,regs)})"
            f"\n\nПодтверждённые депозиты USD: {total:.2f} $ · платежей: {count}"
            f"\nПовторных платежей: {repeats}\nСредний платёж: {avg}"
            f"\nСуммарный внутренний баланс: {partner.usd(balances)}"
            f"\nНачислено админом: {partner.usd(credits)} · списано: {partner.usd(debits)}"
            f"\n\nЗа 24 ч по журналу · уникальные пользователи\nСтарт: {recent[0]} · регистрация: {recent[1]} · депозит: {recent[2]}"
            "\n\nКрупнейшие источники · пользователи / с депозитом\n"+
            ("\n".join(f"{tag}: {nums[0]} / {nums[1]}" for tag,nums in top) or "Пока нет данных."))


def user_label(row):
    return partner.profile_label(row["display_name"], row["username"])[:100] or "Пользователь"


def event_lines(c, rows):
    lines = []
    for row in rows:
        when = datetime.fromisoformat(row["at"]).replace(tzinfo=timezone.utc).astimezone(KYIV)
        amount = f" · {row['amount']} {row['currency'] or ''}" if row["amount"] is not None else ""
        lines.append(f"{when:%d.%m.%y %H:%M} · {LABELS.get(row['kind'],row['kind'])}{amount}\n"
                     f"{user_label(row)} · /user_{row['uid']}")
    return "\n\n".join(lines)


EVENTS = "SELECT e.*,p.display_name,p.username FROM user_events e LEFT JOIN telegram_profiles p ON p.uid=e.uid "


def journal(c, uid=None, before=None):
    filters, args = [], []
    if uid is not None:
        filters.append("e.uid=?")
        args.append(uid)
    if before:
        filters.append("e.id<?")
        args.append(before)
    where = "WHERE "+" AND ".join(filters) if filters else ""
    rows = c.execute(EVENTS+where+" ORDER BY e.id DESC LIMIT ?", (*args,PAGE+1)).fetchall()
    title = "📋 Журнал · время Киева"
    if uid is not None:
        person = c.execute("""SELECT p.display_name,p.username,a.tag,u.active FROM
            (SELECT id FROM users UNION SELECT uid FROM acquisition) ids LEFT JOIN users u ON u.id=ids.id
            LEFT JOIN acquisition a ON a.uid=ids.id LEFT JOIN telegram_profiles p ON p.uid=ids.id WHERE ids.id=?""",(uid,)).fetchone()
        if not person:
            return "Пользователь не найден."
        reg, deposits, _ = partner.progress(c,uid)
        title = (f"{user_label(person)} · ID {uid}\nИсточник: {person['tag'] or 'direct'}"
                 f" · регистрация: {'да' if reg else 'нет'} · доступ: {'открыт' if person['active'] else 'закрыт'}"
                 f"\nДепозиты USD за всё время: {deposits:.2f} $\nБаланс: {partner.usd(partner.credit_balance(c,uid))}\n\n"+title)
    result = title+"\n\n"+(event_lines(c,rows[:PAGE]) or "Записей с момента подключения журнала пока нет.")
    if len(rows)>PAGE:
        prefix = f"user_{uid}" if uid is not None else "events"
        result += f"\n\nРанее: /{prefix}_{rows[PAGE-1]['id']}"
    return result


