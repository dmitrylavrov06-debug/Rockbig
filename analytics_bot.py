"""Private Telegram reporting bot for GOLDEN KEF."""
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
import admin_technical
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
    return (f"📊 GOLDEN KEF · за всё время\n\nПользователей: {users}\nНажали /start: {starts}"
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


def users_page(c, after=0):
    rows = c.execute("""SELECT id,display_name,username FROM (SELECT id FROM users UNION SELECT uid FROM acquisition)
        LEFT JOIN telegram_profiles ON uid=id WHERE id>? ORDER BY id LIMIT ?""",(after,PAGE+1)).fetchall()
    body = "\n".join(f"{user_label(r)} · /user_{r['id']}" for r in rows[:PAGE]) or "Список пока пуст."
    if len(rows)>PAGE:
        body += f"\n\nДалее: /users_{rows[PAGE-1]['id']}"
    return "👥 Пользователи\n\n"+body


def report(c, command):
    if command in ("/start","/stats","📊 Статистика"):
        return summary(c)
    if command in ("📋 Журнал","/events"):
        return journal(c)
    if command in ("👥 Пользователи","/users"):
        return users_page(c)
    if command in ("🔎 Поиск","/search"):
        return "Пришли Telegram ID или @username пользователя."
    match = re.fullmatch(r"/(users|events)_([0-9]{1,18})",command)
    if match:
        return users_page(c,int(match[2])) if match[1]=="users" else journal(c,before=int(match[2]))
    match = re.fullmatch(r"(?:/user_)?([0-9]{1,18})(?:_([0-9]{1,18}))?",command)
    if match:
        return journal(c,int(match[1]),int(match[2]) if match[2] else None)
    if re.fullmatch(r"@[A-Za-z0-9_]{1,32}",command):
        rows = c.execute("SELECT uid FROM telegram_profiles WHERE username=? COLLATE NOCASE ORDER BY uid",(command[1:],)).fetchall()
        if len(rows)==1:
            return journal(c,rows[0][0])
        return "\n".join(f"/user_{r[0]}" for r in rows[:30]) or "Пользователь не найден."
    return "Выбери раздел в меню или отправь Telegram ID."


def api(token, method, **fields):
    data = urlencode({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(dict,list)) else v for k,v in fields.items()})
    req = Request(f"https://api.telegram.org/bot{token}/{method}",data=data.encode())
    with urlopen(req,timeout=25) as response:
        return json.load(response)["result"]


def security_alerts(token,admin):
    now=int(time.time())//300
    with closing(sqlite3.connect('/opt/luckyjet/data.db',timeout=2)) as c:
        if not c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='security_buckets'").fetchone():
            return
        rows=c.execute("SELECT category,bucket,hits FROM security_buckets WHERE notified=0 AND bucket>=? AND hits>=CASE category WHEN 'telegram' THEN 30 ELSE 10 END ORDER BY bucket LIMIT 6",(now-12,)).fetchall()
        for category,bucket,hits in rows:
            label={'partner':'Партнёрский API','admin':'Административный API','telegram':'Telegram API'}.get(category,category)
            api(token,"sendMessage",chat_id=admin,text=f"⚠️ Подозрительная активность\n{label}: {hits} отказов в доступе за пятиминутный интервал UTC {time.strftime('%H:%M',time.gmtime(bucket*300))}.\nВозможны ошибки авторизации или автоматические запросы. Блокировка не применялась.")
            with c:
                c.execute("UPDATE security_buckets SET notified=1 WHERE category=? AND bucket=?",(category,bucket))

def run():
    token, admin = os.environ["ANALYTICS_BOT_TOKEN"],int(os.environ["ADMIN_ID"])
    state_path = Path(os.environ["STATE_DIRECTORY"])/"cursor.db"
    with closing(sqlite3.connect(state_path)) as state:
        state.execute("CREATE TABLE IF NOT EXISTS settings(id INTEGER PRIMARY KEY, offset INTEGER, live INTEGER)")
        state.execute("INSERT OR IGNORE INTO settings VALUES (1,0,NULL)")
        state.execute("CREATE TABLE IF NOT EXISTS support_state(id INTEGER PRIMARY KEY, ticket INTEGER)")
        state.execute("INSERT OR IGNORE INTO support_state VALUES(1,NULL)")
        state.commit()
        while True:
            try:
                offset, live = state.execute("SELECT offset,live FROM settings WHERE id=1").fetchone()
                updates = api(token,"getUpdates",offset=offset,timeout=3,allowed_updates=["message","callback_query"])
                for update in updates:
                    callback = update.get("callback_query")
                    msg = update.get("message",{})
                    if callback and callback.get("from",{}).get("id")==admin and callback.get("message",{}).get("chat",{}).get("id")==admin:
                        api(token,"answerCallbackQuery",callback_query_id=callback["id"])
                        msg = {"chat":{"type":"private","id":admin},"from":{"id":admin},"text":callback.get("data","")}
                    if msg.get("chat",{}).get("type")=="private" and msg["chat"]["id"]==admin and msg.get("from",{}).get("id")==admin:
                        command = msg.get("text","").strip()
                        if command in ("⚙️ Панель управления","/admin"):
                            domain=os.environ.get("DOMAIN","")
                            if domain:
                                api(token,"sendMessage",chat_id=admin,text="GOLDEN KEF Admin",reply_markup={"inline_keyboard":[[{"text":"Открыть панель управления","web_app":{"url":"https://"+domain+"/admin"}}]]})
                            else:
                                api(token,"sendMessage",chat_id=admin,text="DOMAIN не настроен. Запусти install-support-admin.sh.")
                            state.execute("UPDATE settings SET offset=? WHERE id=1",(update["update_id"]+1,))
                            state.commit()
                            continue
                        if command in ("💬 Чат поддержки","/support_app"): 
                            domain=os.environ.get("DOMAIN","")
                            if domain:
                                api(token,"sendMessage",chat_id=admin,text="GOLDEN KEF Support",reply_markup={"inline_keyboard":[[{"text":"Открыть панель поддержки","web_app":{"url":"https://"+domain+"/support/admin"}}]]})
                            else:
                                api(token,"sendMessage",chat_id=admin,text="DOMAIN не настроен.")
                            state.execute("UPDATE settings SET offset=? WHERE id=1",(update["update_id"]+1,))
                            state.commit()
                            continue
                        selected = state.execute("SELECT ticket FROM support_state WHERE id=1").fetchone()[0]
                        match = re.fullmatch(r"/reply_(\d{1,18})",command)
                        if match:
                            state.execute("UPDATE support_state SET ticket=? WHERE id=1",(int(match[1]),))
                            technical = "Напиши текст ответа. Для отмены: /cancel"
                        elif command == "/cancel":
                            state.execute("UPDATE support_state SET ticket=NULL WHERE id=1")
                            technical = "Ответ отменён."
                        elif selected is not None and command and not command.startswith("/") and command not in [b for row in MENU["keyboard"] for b in row]:
                            technical = support.report(f"/reply_{selected} {command}") or "Ответ должен содержать до 1200 символов."
                            if len(command)<=1200:
                                state.execute("UPDATE support_state SET ticket=NULL WHERE id=1")
                        else:
                            if selected is not None:
                                state.execute("UPDATE support_state SET ticket=NULL WHERE id=1")
                            technical = support.report(command)
                        if technical is None:
                            technical = admin_technical.report(command)
                        if technical is not None:
                            answer = technical
                        else:
                            with closing(database()) as c:
                                if command in ("📡 Эфир","/live"):
                                    if live is None:
                                        live = c.execute("SELECT coalesce(max(id),0) FROM user_events").fetchone()[0]
                                    answer = "Эфир включён. Новые события придут в этот чат."
                                elif command in ("📵 Выключить эфир","/quiet"):
                                    live = None
                                    answer = "Эфир выключен. Журнал продолжает записываться."
                                else:
                                    answer = report(c,command)
                        detail = re.fullmatch(r"/ticket_(\d{1,18})",command)
                        markup = support.actions(int(detail[1])) if detail else None
                        api(token,"sendMessage",chat_id=admin,text=answer,reply_markup=markup or MENU)
                    state.execute("UPDATE settings SET offset=?,live=? WHERE id=1",(update["update_id"]+1,live))
                    state.commit()
                security_alerts(token,admin)
                for mid,ticket,uid in support.web_pending("user"):
                    if not support.web_claim(mid):
                        continue
                    try:
                        api(token,"sendMessage",chat_id=admin,text=f"🎧 Новое сообщение в Mini App поддержки · №{ticket} · /user_{uid}",**({"reply_markup":{"inline_keyboard":[[{"text":"Открыть чат","web_app":{"url":"https://"+os.environ["DOMAIN"]+"/support/admin?ticket="+str(ticket)}}]]}} if os.environ.get("DOMAIN") else {}))
                    except HTTPError as error:
                        support.web_mark(mid,0 if error.code==429 else -1)
                    except (URLError,TimeoutError,OSError):
                        support.web_mark(mid,-2)
                    else:
                        support.web_mark(mid,1)
                for ticket,uid,body in support.pending("notice"):
                    if not support.claim_notice(ticket):
                        continue
                    try:
                        api(token,"sendMessage",chat_id=admin,text=f"🎧 Новое обращение №{ticket} · /user_{uid}\n\n{body}\n\n/ticket_{ticket}",reply_markup=support.actions(ticket))
                    except HTTPError:
                        support.mark(ticket,"notice",0)
                        raise
                if live is not None:
                    with closing(database()) as c:
                        rows = c.execute(EVENTS+"WHERE e.id>? ORDER BY e.id LIMIT ?",(live,PAGE)).fetchall()
                        text = event_lines(c,rows)
                    if rows:
                        api(token,"sendMessage",chat_id=admin,text=text)
                        state.execute("UPDATE settings SET live=? WHERE id=1",(rows[-1]["id"],))
                        state.commit()
            except HTTPError as error:
                logging.warning("Telegram HTTP %s",error.code)
                if error.code==403:
                    state.execute("UPDATE settings SET live=NULL WHERE id=1")
                    state.commit()
                time.sleep(5)
            except (URLError, TimeoutError, sqlite3.Error, OSError):
                logging.warning("Временная ошибка соединения или базы")
                time.sleep(5)


if __name__=="__main__":
    run()
