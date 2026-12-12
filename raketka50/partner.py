"""Shared partner settings for the bot and the Web App."""
import hashlib
import hmac
from pathlib import Path
from decimal import Decimal
import sqlite3
import re
import secrets
from contextlib import closing
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

DB = "/var/lib/raketka50/data.db"
PROMO_CODE = "BIGROCKET"


def promo_copy(text):
    # Read old overrides without rewriting the admin's text, URLs or brand names.
    return re.sub(r'(?i)(\bпромо[ -]?код(?:ом|а|у)?\b[\s:—–\-«"“]*)(?:RAKETKA50|GOLDENKEF)\b',
                  lambda match: match[1] + PROMO_CODE, text)


# Shared admin-managed Telegram copy. Existing DB and deployment paths are reused.
# Keys are stable; never use editable strings as callback IDs or command names.
BOT_COPY = {
    "menu_app": ("Меню · приложение", "🚀 Открыть приложение", 48),
    "menu_aviator": ("Меню · Aviator", "✈️ Aviator", 48),
    "menu_support": ("Меню · поддержка", "🎧 Поддержка", 48),
    "menu_home": ("Меню · главное меню", "🏠 Главное меню", 48),
    "app_button": ("Кнопка приложения", "Открыть приложение", 64),
    "app_message": ("Сообщение открытия приложения", 'В приложении ты найдёшь сигналы на игры Aviator и Lucky Jet 👇 Нажми на кнопку "Открыть приложение"', 400),
    "support_title": ("Заголовок поддержки", "🎧 Центр поддержки", 400),
    "support_button": ("Кнопка поддержки", "Открыть поддержку", 64),
    "support_chat": ("Кнопка чата", "Открыть чат", 64),
    "support_received": ("Подтверждение обращения", "Обращение №{ticket} принято. Ответ придёт сюда.", 400),
    "support_limit": ("Лимит обращений", "Лимит обращений: 5 в час. Попробуйте позже.", 400),
    "support_length": ("Проверка длины обращения", "Введите от 1 до 1200 символов.", 400),
    "support_new_reply": ("Уведомление о новом ответе", "🎧 Новый ответ поддержки · №{ticket}", 400),
    "support_reply_title": ("Заголовок ответа поддержки", "🎧 Ответ поддержки · №{ticket}", 400),
    "history_private": ("История · личный чат", "Откройте личный чат с ботом и отправьте /history.", 400),
    "history_locked": ("История · нет доступа", "История доступна после активации доступа.", 400),
    "history_error": ("История · ошибка", "Не удалось загрузить историю. Попробуйте позже.", 400),
    "history_title": ("История · заголовок", "Последние записанные раунды Lucky Jet", 400),
    "history_empty": ("История · нет данных", "В истории пока нет завершённых раундов.", 400),
    "welcome_title": ("Приветствие", "🚀 Добро пожаловать в РАКЕТКА50!", 300),
    "welcome_info": ("Приветствие · описание", "Проходимость наших сигналов для Aviator и Lucky Jet составляет более 80%, а доступ к ним ты можешь получить прямо сейчас БЕСПЛАТНО 👇", 400),
    "welcome_registration": ("Приветствие · регистрация",
        f"1️⃣ Начни с регистрации в казино 1win. Введи промокод {PROMO_CODE} и получи ULTRA-бонус 🎁", 300),
    "registered_title": ("Регистрация · заголовок статуса", "✅ Регистрация подтверждена!", 250),
    "registered_info": ("Регистрация · информация", "Твой игровой аккаунт связан с ботом.", 300),
    "deposit_title": ("Пополнение · заголовок статуса", "💳 Для доступа учтено:", 100),
    "deposit_complete": ("Пополнение · подтверждение", "Пополнения подтверждены.", 300),
    "access_title": ("Доступ · заголовок уведомления", "🔓 Сигналы открыты!", 200),
    "access_return": ("Доступ · приветствие пользователя", "👋 С возвращением в РАКЕТКА50! Доступ открыт.", 300),
    "access_button": ("Доступ · кнопка приложения", "🚀 Открыть сигналы", 64),
    "partner_register": ("Регистрация · кнопка", "🚀 Зарегистрироваться", 64),
    "partner_account": ("Аккаунт · кнопка", "💳 Открыть мой аккаунт", 64),
    "recover_ready": ("Смена аккаунта · новая ссылка", f"Новая ссылка готова. Зарегистрируйся по кнопке ниже. Промокод {PROMO_CODE}", 300),
    "recover_lost": ("Смена аккаунта · кнопка", "Потерял аккаунт", 64),
    "recover_new": ("Смена аккаунта · новый аккаунт", "↩ Зарегистрировать новый аккаунт", 64),
    "recover_keep": ("Смена аккаунта · оставить текущий", "Оставить текущий аккаунт", 64),
    "recover_back": ("Смена аккаунта · вернуться", "Вернуться к регистрации", 64),
    "recover_stale": ("Смена аккаунта · устаревший запрос", "Этот шаг уже неактуален. Открой /start.", 180),
    "registration_check": ("Регистрация · кнопка проверки", "✅ Я зарегистрировался", 64),
    "registration_wait": ("Регистрация · ожидание подтверждения",
                          "Ждём активации аккаунта. Регистрироваться повторно не нужно. "
                          "Я напишу сюда, когда придёт ответ. Если ждёшь давно, обратись в поддержку.", 190),
    "registration_ok": ("Регистрация · ответ при проверке", "✅ Регистрация подтверждена. Нажми /start, чтобы увидеть текущий статус.", 190),
}
BOT_MENU_KEYS = ("menu_app","menu_aviator","menu_support","menu_home")

def aviator_demo_values(slot):
    """Synthetic rolling sample; the public browser uses the same integer algorithm."""
    def sample(index):
        state = index % 2147483646 + 1
        for _ in range(3):
            state = state * 48271 % 2147483647
        return 100 + state % 901
    return sample(slot + 1000000), [sample(slot - i) for i in range(100)]


def aviator_demo_summary(now=None):
    from datetime import datetime, timezone
    stamp = now if now is not None else datetime.now(timezone.utc)
    slot = int(stamp.timestamp()) // 20
    example, values = aviator_demo_values(slot)
    def fmt(cents):
        return f"{cents / 100:.2f}×"
    return (
        "✈️ AVIATOR · РАКЕТКА50 · ДЕМО\n\n"
        "Случайные тестовые данные, не реальные раунды.\n\n"
        f"Демо-сигнал (случайный пример): {fmt(example)}\n"
        f"Среднее 10 демо-значений: {fmt(sum(values[:10])/10)}\n"
        f"Среднее 100 демо-значений: {fmt(sum(values)/100)}\n\n"
        "Синтетическая история:\n" + " · ".join(fmt(v) for v in values[:10]) +
        "\n\nНовые данные каждые 20 секунд; повторите /aviator для обновления. Не прогноз и не рекомендация делать ставки. 18+."
    )


def aviator_bot_summary(path=None, now=None):
    """Describe completed Aviator observations, never a prediction or a wager."""
    import json
    import math
    import os
    import statistics
    from datetime import datetime, timezone

    if path is None and os.environ.get("RAKETKA50_AVIATOR_MODE", "demo") != "real":
        return aviator_demo_summary(now)

    unavailable = "✈️ AVIATOR · РАКЕТКА50\n\nИстория Aviator пока недоступна. Отдельный источник завершённых раундов не подключён или временно недоступен."
    warning = "\n\n18+ · Историческая статистика не предсказывает следующий раунд и не является рекомендацией делать ставки."
    try:
        source = Path(path if path is not None else os.environ.get(
            "RAKETKA50_AVIATOR_DATA", "/var/lib/aviator-history/round-view.json"))
        if source.stat().st_size > 2_000_000:
            return unavailable + warning
        data = json.loads(source.read_text(encoding="utf-8"))
        if data["game"] != "aviator" or not isinstance(data["rounds"], list):
            return unavailable + warning
        latest = datetime.fromisoformat(data["updated_at"].replace("Z", "+00:00"))
        if latest.tzinfo is None:
            return unavailable + warning
        age = ((now if now is not None else datetime.now(timezone.utc)) - latest).total_seconds()
        if not 0 <= age <= 300:
            return "✈️ AVIATOR · РАКЕТКА50\n\nДанные устарели. Свежая история Aviator пока недоступна." + warning
        values, seen = [], set()
        for row in data["rounds"][:100]:
            if not isinstance(row, list) or len(row) != 2 or not isinstance(row[0], str) or not row[0] or row[0] in seen:
                return unavailable + warning
            if isinstance(row[1], bool) or not isinstance(row[1], (int, float)):
                return unavailable + warning
            v = float(row[1])
            if not math.isfinite(v) or v < 1:
                return unavailable + warning
            seen.add(row[0])
            values.append(v)
        if not values:
            return unavailable + warning

        def fmt(v):
            return f"{v:.2f}×"

        median = fmt(statistics.median(values[:10])) if len(values) >= 10 else "Недостаточно данных"
        mean10 = fmt(statistics.mean(values[:10])) if len(values) >= 10 else "—"
        mean100 = fmt(statistics.mean(values[:100])) if len(values) >= 100 else "—"
        recent = " · ".join(fmt(v) for v in values[:10])
        stamp = latest.astimezone(timezone.utc).strftime("%d.%m.%Y %H:%M:%S UTC")
        return (
            "✈️ AVIATOR · РАКЕТКА50\n\n"
            f"Медиана последних 10 (демонстрационный ориентир): {median}\n"
            f"Среднее за 10: {mean10}\n"
            f"Среднее за 100: {mean100}\n"
            f"Раундов в выборке: {len(values)}\n\n"
            f"Последние завершённые раунды:\n{recent}\n\n"
            f"Последняя запись: {stamp}" + warning
        )
    except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError):
        return unavailable + warning


def bot_text_catalog():
    return {"ru.bot."+key: {"default":default,"label":"Telegram-бот · "+label,"locale":"ru","max_length":limit,
                            "placeholders":sorted(_bot_placeholders(default))}
            for key,(label,default,limit) in BOT_COPY.items()}

def _bot_placeholders(value):
    from string import Formatter
    names=set()
    for _,name,spec,conversion in Formatter().parse(value):
        if name is not None:
            if not re.fullmatch(r"[a-z_]+",name) or spec or conversion:
                raise ValueError("Invalid placeholder")
            names.add(name)
    return names

def validate_bot_text(key,value):
    _,default,limit=BOT_COPY[key]
    if not value or len(value.encode("utf-16-le"))//2>limit:
        raise ValueError("Invalid length")
    if _bot_placeholders(value)!=_bot_placeholders(default):
        raise ValueError("Keep the original placeholders")
    if key in BOT_MENU_KEYS:
        if "\n" in value or value.startswith("/") or any(value==BOT_COPY[k][1] for k in BOT_MENU_KEYS if k!=key):
            raise ValueError("Invalid menu label")

def bot_text(key, **values):
    default=BOT_COPY[key][1]
    value=default
    try:
        with closing(sqlite3.connect(Path(DB).resolve().as_uri()+"?mode=ro",uri=True,timeout=.25)) as c:
            row=c.execute("SELECT value FROM site_text_override WHERE key=?",("ru.bot."+key,)).fetchone()
        if row:
            validate_bot_text(key,row[0])
            value=promo_copy(row[0])
    except (sqlite3.Error,OSError,ValueError):
        pass
    return value.format(**values)

def bot_menu_matches(key,value):
    # Existing keyboards using the original labels remain functional.
    return isinstance(value,str) and not value.startswith("/") and value in (BOT_COPY[key][1],bot_text(key))


def render_bot_stage_copy(text):
    # Called only after stage selection; original queued notices and action IDs
    # stay unchanged. Payment amounts and risk warnings remain in the source.
    keys=("welcome_title","welcome_info","welcome_registration","registered_title","registered_info",
          "deposit_title","deposit_complete","access_title")
    replacements={BOT_COPY[k][1]:bot_text(k) for k in keys}
    pattern=re.compile("|".join(re.escape(v) for v in sorted(replacements,key=len,reverse=True)))
    return pattern.sub(lambda m: replacements[m.group(0)],text)


def postback_token(event):
    key = Path("/var/lib/raketka50/postback.key").read_bytes().strip()
    if not key:
        raise ValueError("Missing postback key")
    return hmac.new(key, ("la44:" + event).encode(), hashlib.sha256).hexdigest()


def valid_url(url):
    try:
        parts = urlsplit(url)
        return (len(url) <= 2048 and parts.scheme == "https" and bool(parts.hostname)
                and "." in parts.hostname and parts.username is None and parts.password is None
                and parts.port in (443, None) and "\\" not in url
                and all(not c.isspace() and ord(c) >= 32 for c in url))
    except ValueError:
        return False


def status():
    with closing(sqlite3.connect(DB)) as conn:
        values = dict(conn.execute("SELECT k,v FROM settings WHERE k IN ('partner_url','partner_clicks')"))
    return values.get("partner_url", ""), int(values.get("partner_clicks", 0))


def configure(url):
    if not valid_url(url):
        raise ValueError("Invalid partner URL")
    with closing(sqlite3.connect(DB)) as conn, conn:
        conn.execute("INSERT OR REPLACE INTO settings(k,v) VALUES ('partner_url',?)", (url,))


def game_partner_url(game, website, telegram_url):
    if game not in ("aviator","luckyjet") or website:
        raise ValueError("Unknown game")
    return telegram_url


def count_click(uid, expected, *, website=False, game="luckyjet"):
    with closing(sqlite3.connect(DB)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT v FROM settings WHERE k='partner_url'").fetchone()
        if not conn.execute("SELECT 1 FROM users WHERE id=?", (uid,)).fetchone():
            raise PermissionError
        configured = game_partner_url(game, website, row[0] if row else "")
        if configured != expected or not valid_url(configured):
            raise ValueError
        conn.execute("""INSERT INTO settings(k,v) VALUES ('partner_clicks','1')
                        ON CONFLICT(k) DO UPDATE SET v=CAST(v AS INTEGER)+1""")
        click_id = secrets.token_hex(16)
        conn.execute("INSERT OR IGNORE INTO acquisition(uid,tag) VALUES (?,'direct')", (uid,))
        conn.execute("UPDATE acquisition SET opened=1,clicked=1 WHERE uid=?", (uid,))
        conn.execute("INSERT INTO acquisition_clicks VALUES (?,?)", (click_id,uid))
        return tracked_url(expected, click_id)


def tracked_url(expected, click_id):
    if "{click_id}" in expected:
        return expected.replace("{click_id}", click_id)
    parts = urlsplit(expected)
    if parts.hostname == "r1wapac.com":
        params = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True) if k != "sub1"]
        params.append(("sub1", click_id))
        return urlunsplit(parts._replace(query=urlencode(params)))
    base, fragment, anchor = expected.partition("#")
    return base + ("&" if "?" in base else "?") + "subid=" + click_id + fragment + anchor


def initialize():
    with closing(sqlite3.connect(DB)) as conn, conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS user_events(
                id INTEGER PRIMARY KEY, uid INTEGER NOT NULL, kind TEXT NOT NULL,
                amount TEXT, currency TEXT, at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE INDEX IF NOT EXISTS user_events_uid ON user_events(uid,id);
            CREATE TABLE IF NOT EXISTS acquisition_sources(tag TEXT PRIMARY KEY);
            CREATE TABLE IF NOT EXISTS acquisition(
                uid INTEGER PRIMARY KEY, tag TEXT NOT NULL, started INTEGER DEFAULT 0,
                opened INTEGER DEFAULT 0, clicked INTEGER DEFAULT 0,
                registered INTEGER DEFAULT 0, deposited INTEGER DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS first_deposit_receipts(
                uid INTEGER PRIMARY KEY, click_id TEXT NOT NULL, amount TEXT, currency TEXT
            );
            CREATE TABLE IF NOT EXISTS retired_clicks(id TEXT PRIMARY KEY);
            CREATE TABLE IF NOT EXISTS registration_resets(
                uid INTEGER PRIMARY KEY, token TEXT NOT NULL, click_id TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS previous_first_deposits(
                click_id TEXT PRIMARY KEY, uid INTEGER NOT NULL, amount TEXT, currency TEXT
            );
            CREATE INDEX IF NOT EXISTS previous_first_uid ON previous_first_deposits(uid);
            CREATE TABLE IF NOT EXISTS telegram_profiles(
                uid INTEGER PRIMARY KEY, display_name TEXT NOT NULL, username TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS admin_debits(
                token TEXT PRIMARY KEY, uid INTEGER NOT NULL, cents INTEGER NOT NULL CHECK(cents>0),
                admin_id INTEGER NOT NULL, deposit_target INTEGER NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            CREATE INDEX IF NOT EXISTS admin_debits_uid ON admin_debits(uid);
            CREATE TABLE IF NOT EXISTS admin_credits(
                token TEXT PRIMARY KEY, uid INTEGER NOT NULL, cents INTEGER NOT NULL CHECK(cents>0),
                admin_id INTEGER NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE INDEX IF NOT EXISTS admin_credits_uid ON admin_credits(uid);
            CREATE TABLE IF NOT EXISTS repeat_deposits(
                transaction_id TEXT PRIMARY KEY, uid INTEGER NOT NULL, cents INTEGER NOT NULL
            );
            CREATE INDEX IF NOT EXISTS repeat_deposits_uid ON repeat_deposits(uid);
            CREATE TABLE IF NOT EXISTS partner_notices(
                id INTEGER PRIMARY KEY, uid INTEGER NOT NULL, message TEXT NOT NULL,
                retry_at INTEGER DEFAULT 0
            );
            CREATE INDEX IF NOT EXISTS acquisition_tag ON acquisition(tag);
            CREATE TABLE IF NOT EXISTS acquisition_clicks(id TEXT PRIMARY KEY, uid INTEGER NOT NULL);
            INSERT OR IGNORE INTO acquisition_sources VALUES ('direct');
        """)
        conn.execute("BEGIN IMMEDIATE")
        if "action" not in {column[1] for column in conn.execute("PRAGMA table_info(partner_notices)")}:
            conn.execute("ALTER TABLE partner_notices ADD COLUMN action TEXT")
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='access_resets'").fetchone():
            conn.execute("""CREATE TABLE access_resets(uid INTEGER PRIMARY KEY, repeat_cutoff INTEGER,
                            debit_cutoff INTEGER, credit_cutoff INTEGER, bonus_cents INTEGER)""")
            # Earlier confirmation prompts promised to retain the qualifying amount.
            conn.execute("DELETE FROM registration_resets")


def create_source(tag):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,60}", tag):
        raise ValueError
    with closing(sqlite3.connect(DB)) as conn, conn:
        conn.execute("INSERT OR IGNORE INTO acquisition_sources VALUES (?)", (tag,))


def record_event(conn, uid, kind, amount=None, currency=None):
    conn.execute("INSERT INTO user_events(uid,kind,amount,currency) VALUES (?,?,?,?)",
                 (uid, kind, str(amount) if amount is not None else None, currency))


def visit(uid, *, start_tag=None):
    with closing(sqlite3.connect(DB)) as conn, conn:
        known = conn.execute("SELECT tag FROM acquisition_sources WHERE tag=?", (start_tag,)).fetchone()
        conn.execute("INSERT OR IGNORE INTO acquisition(uid,tag) VALUES (?,?)",
                     (uid, known[0] if known else "direct"))
        if start_tag is not None:
            record_event(conn, uid, "start")
        field = "opened" if start_tag is None else "started"
        conn.execute(f"UPDATE acquisition SET {field}=1 WHERE uid=? AND {field}=0", (uid,))


def report(page, size=10):
    with closing(sqlite3.connect(DB)) as conn:
        return conn.execute("""
            SELECT s.tag, total(a.started),total(a.opened),total(a.clicked),
                   total(a.registered),total(a.deposited)
            FROM acquisition_sources s LEFT JOIN acquisition a ON a.tag=s.tag
            GROUP BY s.tag ORDER BY s.tag LIMIT ? OFFSET ?
        """, (size+1, page*size)).fetchall()


def progress(conn, uid):
    registered, = conn.execute("SELECT registered FROM acquisition WHERE uid=?", (uid,)).fetchone() or (0,)
    first = conn.execute("SELECT amount FROM first_deposit_receipts WHERE uid=? AND currency='USD'", (uid,)).fetchone()
    repeats, = conn.execute("SELECT SUM(cents) FROM repeat_deposits WHERE uid=?", (uid,)).fetchone()
    total = Decimal(first[0]) if first and first[0] is not None else Decimal(0)
    previous = conn.execute("SELECT amount FROM previous_first_deposits WHERE uid=? AND currency='USD' AND amount IS NOT NULL", (uid,))
    archived = [Decimal(amount) for amount, in previous]
    total += sum(archived) + Decimal(repeats or 0) / 100
    return bool(registered), total, bool(first and first[0] is not None or repeats is not None or archived)


def reset_record(conn, uid):
    return conn.execute("SELECT repeat_cutoff,debit_cutoff,credit_cutoff,bonus_cents FROM access_resets WHERE uid=?",
                        (uid,)).fetchone()


def current_deposits(conn, uid, reset):
    registered, total, paid = progress(conn, uid)
    if reset is None:
        return registered, total, paid
    first = conn.execute("SELECT amount FROM first_deposit_receipts WHERE uid=? AND currency='USD'", (uid,)).fetchone()
    repeats, = conn.execute("SELECT SUM(cents) FROM repeat_deposits WHERE uid=? AND rowid>?", (uid, reset[0])).fetchone()
    return registered, (Decimal(first[0]) if first and first[0] is not None else Decimal(0)) + Decimal(repeats or 0)/100, bool(first or repeats is not None)


def access_progress(conn, uid):
    reset = reset_record(conn, uid)
    registered, deposits, paid = current_deposits(conn, uid, reset)
    row = conn.execute("SELECT deposit_target FROM admin_debits WHERE uid=? AND rowid>? ORDER BY rowid DESC LIMIT 1",
                       (uid, reset[1] if reset else 0)).fetchone()
    if row:
        return registered, max(Decimal(0), 20 + deposits - Decimal(row[0]) / 100), True
    return registered, deposits, paid


REGISTRATION_HINT = "Начни с регистрации по кнопке выше. При успешной регистрации аккаунт подвяжется автоматически ✅"
OLD_MINI_HINT = "1️⃣ Зарегистрируйся в 1win по своей ссылке и введи промокод RAKETKA50.\n2️⃣ Вернись в чат и нажми «✅ Я зарегистрировался». Я напишу, когда придёт подтверждение.\n\nДля доступа к сигналам нужно пополнить счёт на общую сумму 20 $. 18+"


def mini_hint(text):
    # Older installations may have saved the original Telegram copy in the Mini App editor.
    if promo_copy(text).split() == promo_copy(OLD_MINI_HINT).split():
        return REGISTRATION_HINT
    return promo_copy(text)


REGISTRATION_FIELDS = {
    game: f"ru.mini_{game}.registration.hint" for game in ("luckyjet", "aviator")
}


def stage_text(registered, total, paid, game="luckyjet", *, registration_hint=None):
    if not registered:
        if registration_hint is None:
            return "\n\n".join(BOT_COPY[key][1] for key in
                                 ("welcome_title", "welcome_info", "welcome_registration"))
        name = "Aviator" if game == "aviator" else "Lucky Jet"
        return (f"🚀 Добро пожаловать в РАКЕТКА50!\n\nУ каждого раунда {name} своя история. "
                f"Внутри — лента коэффициентов, статистика и сигнал на следующий раунд.\n\n{registration_hint}")
    if not paid:
        return "✅ Регистрация подтверждена!\n\nТвой игровой аккаунт связан с ботом. Следующий шаг — пополнение. Открой свой аккаунт по кнопке ниже. Я сообщу, когда платёж будет учтён."
    if total < 20:
        return (f"💳 Для доступа учтено: {total:.2f} $ из 20 $.\n\nДо открытия сигналов осталось {20-total:.2f} $. "
                "Пополнения складываются. Когда общая сумма достигнет 20 $, кнопка сигналов придёт в Telegram.")
    return "Пополнения подтверждены."


def stage(uid, game="luckyjet"):
    with closing(sqlite3.connect(DB)) as conn:
        registered, total, paid = access_progress(conn, uid)
        hint = REGISTRATION_HINT
        if not registered and game in REGISTRATION_FIELDS:
            # Older installations may not have opened the editor yet.
            if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='site_text_override'").fetchone():
                row = conn.execute("SELECT value FROM site_text_override WHERE key=?",
                                   (REGISTRATION_FIELDS[game],)).fetchone()
                if row and row[0].strip():
                    hint = mini_hint(row[0])
    return {"registered": registered,
            "art": "welcome" if not registered else ("deposit" if paid else "registration"),
            "text": stage_text(registered, total, paid, game, registration_hint=hint)}


def invitation(uid, *, include_click=False):
    url, _ = status()
    if not valid_url(url):
        return None
    with closing(sqlite3.connect(DB)) as conn, conn:
        conn.execute("INSERT OR IGNORE INTO users(id) VALUES (?)", (uid,))
        active, = conn.execute("SELECT active FROM users WHERE id=?", (uid,)).fetchone()
        if active:
            return None
        registered, total, paid = access_progress(conn, uid)
        click_id = secrets.token_hex(16)
        conn.execute("INSERT INTO acquisition_clicks VALUES (?,?)", (click_id, uid))
        offer = stage_text(registered, total, paid), ("💳 Открыть мой аккаунт" if registered else "🚀 Зарегистрироваться"), tracked_url(url, click_id)
        return (*offer, click_id) if include_click else offer


def conversion(click_id, event, amount=None, currency=None, transaction_id=None):
    with closing(sqlite3.connect(DB)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT uid FROM acquisition_clicks WHERE id=?", (click_id,)).fetchone()
        if row is None:
            return False
        uid = row[0]
        if conn.execute("SELECT 1 FROM retired_clicks WHERE id=?", (click_id,)).fetchone():
            return True
        registered, old_total, was_paid = access_progress(conn, uid)
        if event == "registration":
            if registered:
                return True
            conn.execute("UPDATE acquisition SET registered=1,clicked=1 WHERE uid=?", (uid,))
        elif event == "repeat_deposit":
            cents = amount * 100
            if currency != "USD" or not transaction_id or cents != cents.to_integral_value():
                raise ValueError("Invalid repeat deposit")
            inserted = conn.execute("INSERT OR IGNORE INTO repeat_deposits VALUES (?,?,?)",
                                    (transaction_id, uid, int(cents)))
            if not inserted.rowcount:
                return True
        else:
            receipt = conn.execute("SELECT click_id,amount FROM first_deposit_receipts WHERE uid=?", (uid,)).fetchone()
            recorded = conn.execute("SELECT deposited FROM acquisition WHERE uid=?", (uid,)).fetchone()
            if receipt is None and recorded and recorded[0]:
                return True  # Pre-upgrade event without verified attribution or amount.
            if receipt and (receipt[0] != click_id or receipt[1] is not None):
                return True
            code = currency.strip().upper() if currency else None
            conn.execute("""INSERT INTO first_deposit_receipts VALUES (?,?,?,?)
                            ON CONFLICT(uid) DO UPDATE SET amount=excluded.amount,currency=excluded.currency""",
                         (uid, click_id, str(amount) if amount is not None else None, code))
            conn.execute("UPDATE acquisition SET deposited=1 WHERE uid=?", (uid,))
        if event != "first_deposit" or receipt is None or amount is not None:
            record_event(conn, uid, event, amount, currency)
        registered, total, paid = access_progress(conn, uid)
        if not registered:
            return True
        def notify(message, action=None):
            conn.execute("INSERT INTO partner_notices(uid,message,action) VALUES (?,?,?)", (uid, message, action))
        if event == "registration":
            notify("✅ Регистрация подтверждена!" if paid else stage_text(True, total, False), None if paid else click_id)
        if total >= 20 and (event == "registration" or old_total < 20):
            changed = conn.execute("UPDATE users SET active=1 WHERE id=? AND active=0", (uid,))
            if changed.rowcount:
                notify("🔓 Сигналы открыты!\n\nНажми кнопку — откроется экран Lucky Jet с текущим сигналом модели и историей раундов. Следи за тем, как меняются коэффициенты. Исход раунда заранее неизвестен.", "signals")
        elif paid and total < 20 and (event == "registration" or not was_paid or total != old_total):
            notify(stage_text(True, total, True), click_id)
        return True


def next_notice():
    with closing(sqlite3.connect(DB)) as conn:
        return conn.execute("""SELECT id,uid,message,action FROM partner_notices n
            WHERE retry_at<=strftime('%s','now') AND NOT EXISTS
            (SELECT 1 FROM partner_notices prev WHERE prev.uid=n.uid AND prev.id<n.id)
            ORDER BY id LIMIT 1""").fetchone()


def finish_notice(notice_id, retry=0):
    with closing(sqlite3.connect(DB)) as conn, conn:
        if retry:
            conn.execute("UPDATE partner_notices SET retry_at=strftime('%s','now')+? WHERE id=?", (retry, notice_id))
        else:
            conn.execute("DELETE FROM partner_notices WHERE id=?", (notice_id,))


def credit_balance(conn, uid):
    reset = reset_record(conn, uid)
    _, deposits, _ = current_deposits(conn, uid, reset)
    _, debit_cutoff, credit_cutoff, bonus = reset or (0, 0, 0, 0)
    credits, debits = conn.execute("""SELECT
        (SELECT COALESCE(SUM(cents),0) FROM admin_credits WHERE uid=? AND rowid>?),
        (SELECT COALESCE(SUM(cents),0) FROM admin_debits WHERE uid=? AND rowid>?)""",
        (uid, credit_cutoff, uid, debit_cutoff)).fetchone()
    return int(deposits * 100) + bonus + credits - debits



def find_account(query):
    query = query.strip()
    if query.startswith("https://"):
        try:
            query = dict(parse_qsl(urlsplit(query).query)).get("sub1", "")
        except ValueError:
            return None
    with closing(sqlite3.connect(DB)) as conn:
        if re.fullmatch(r"[0-9a-fA-F]{32}", query):
            row = conn.execute("SELECT uid FROM acquisition_clicks WHERE id=?", (query.lower(),)).fetchone()
            if row is None:
                return None
            uid = row[0]
        elif re.fullmatch(r"[1-9][0-9]{0,18}", query) and int(query) < 2**63:
            uid = int(query)
        else:
            return None
        account = conn.execute("SELECT active FROM users WHERE id=?", (uid,)).fetchone()
        if account is None:
            return None
        registered, deposits, _ = progress(conn, uid)
        return uid, bool(account[0]), registered, deposits, credit_balance(conn, uid)


def add_credit(uid, cents, token, admin_id):
    if type(cents) is not int or not 0 < cents <= 99999999999:
        raise ValueError("Invalid credit")
    with closing(sqlite3.connect(DB)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        if not conn.execute("SELECT 1 FROM users WHERE id=?", (uid,)).fetchone():
            raise ValueError("Unknown user")
        added = conn.execute("""INSERT INTO admin_credits(token,uid,cents,admin_id) VALUES (?,?,?,?)
                                ON CONFLICT(token) DO NOTHING""", (token, uid, cents, admin_id))
        balance = credit_balance(conn, uid)
        if added.rowcount:
            record_event(conn, uid, "credit", Decimal(cents)/100, "USD")
            conn.execute("INSERT INTO partner_notices(uid,message) VALUES (?,?)",
                         (uid, f"На внутренний баланс бота начислено {usd(cents)}. Баланс: {usd(balance)}."))
        return balance


def usd(cents):
    return f"{cents // 100},{cents % 100:02d} $"


def active_ids():
    with closing(sqlite3.connect(DB)) as conn:
        return [uid for uid, in conn.execute("SELECT id FROM users WHERE active=1 ORDER BY id")]


def active_page(page, size=10):
    with closing(sqlite3.connect(DB)) as conn:
        conn.execute("BEGIN")
        total, = conn.execute("SELECT count(*) FROM users WHERE active=1").fetchone()
        page = max(0, min(page, (total-1)//size))
        rows = conn.execute("SELECT id FROM users WHERE active=1 ORDER BY id LIMIT ? OFFSET ?",
                            (size, page*size)).fetchall()
        return total, page, [uid for uid, in rows]


def set_access(uid, enabled):
    with closing(sqlite3.connect(DB)) as conn, conn:
        changed = conn.execute("UPDATE users SET active=? WHERE id=? AND active!=?", (int(enabled), uid, int(enabled)))
        if changed.rowcount and enabled:
            conn.execute("INSERT INTO partner_notices(uid,message,action) VALUES (?,?,'signals')",
                         (uid, "🔓 Доступ открыт. Нажми кнопку, чтобы открыть сигналы."))
        elif changed.rowcount:
            conn.execute("DELETE FROM partner_notices WHERE uid=? AND action='signals'", (uid,))


def queue_broadcast(recipients, text):
    with closing(sqlite3.connect(DB)) as conn, conn:
        queued = conn.executemany("""INSERT INTO partner_notices(uid,message,action)
            SELECT id,?,'broadcast' FROM users WHERE id=? AND active=1""",
            ((text, uid) for uid in recipients))
        return queued.rowcount


def has_access(uid):
    with closing(sqlite3.connect(DB)) as conn:
        return conn.execute("SELECT 1 FROM users WHERE id=? AND active=1", (uid,)).fetchone() is not None

def debit_balance(uid, cents, token, admin_id):
    if type(cents) is not int or not 0 < cents <= 99999999999:
        raise ValueError("Некорректная сумма.")
    with closing(sqlite3.connect(DB)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        balance = credit_balance(conn, uid)
        if conn.execute("SELECT 1 FROM admin_debits WHERE token=?", (token,)).fetchone():
            return balance
        row = conn.execute("SELECT active FROM users WHERE id=?", (uid,)).fetchone()
        if not row or cents > balance:
            raise ValueError(f"Недостаточно средств. Текущий баланс: {usd(balance)}.")
        remaining = balance - cents
        reset = reset_record(conn, uid)
        _, deposits, _ = current_deposits(conn, uid, reset)
        previous = conn.execute("SELECT deposit_target FROM admin_debits WHERE uid=? AND rowid>? ORDER BY rowid DESC LIMIT 1",
                                (uid, reset[1] if reset else 0)).fetchone()
        target = int(deposits * 100) + 2000 - remaining
        if not row[0]:
            target = max(target, previous[0] if previous else 2000)
        conn.execute("INSERT INTO admin_debits(token,uid,cents,admin_id,deposit_target) VALUES (?,?,?,?,?)",
                     (token, uid, cents, admin_id, max(0,target)))
        record_event(conn, uid, "debit", Decimal(cents)/100, "USD")
        text = f"С внутреннего баланса бота списано {usd(cents)}. Остаток: {usd(remaining)}."
        if remaining < 2000:
            conn.execute("UPDATE users SET active=0 WHERE id=?", (uid,))
            conn.execute("DELETE FROM partner_notices WHERE uid=? AND action='signals'", (uid,))
            shortfall = max(0, target - int(deposits * 100))
            text += f" Для доступа к сигналам нужно пополнить игровой аккаунт ещё на {usd(shortfall)}."
        conn.execute("INSERT INTO partner_notices(uid,message) VALUES (?,?)", (uid, text))
        return remaining


def save_profile(conn, uid, name, username):
    conn.execute("""INSERT INTO telegram_profiles VALUES (?,?,?)
                    ON CONFLICT(uid) DO UPDATE SET display_name=excluded.display_name,username=excluded.username
                    WHERE display_name!=excluded.display_name OR username!=excluded.username""",
                 (uid, (name or "").strip(), username or ""))


def remember_profile(uid, name, username):
    with closing(sqlite3.connect(DB)) as conn, conn:
        save_profile(conn, uid, name, username)


def profile_label(name, username):
    return " · ".join(x for x in (name, "@"+username if username else "") if x)


def profile_name(uid):
    with closing(sqlite3.connect(DB)) as conn:
        row = conn.execute("SELECT display_name,username FROM telegram_profiles WHERE uid=?", (uid,)).fetchone()
        return profile_label(*row) if row else ""


def registration_status_text(uid, click_id):
    """Check the current account without creating clicks, events or notifications."""
    with closing(sqlite3.connect(Path(DB).resolve().as_uri() + "?mode=ro", uri=True, timeout=1)) as conn:
        row = conn.execute("""
            SELECT a.registered FROM acquisition_clicks c
            JOIN acquisition a ON a.uid=c.uid
            WHERE c.id=? AND c.uid=?
              AND NOT EXISTS (SELECT 1 FROM retired_clicks r WHERE r.id=c.id)
        """, (click_id, uid)).fetchone()
    if row is None:
        return "Эта кнопка устарела. Отправь /start, чтобы проверить текущий аккаунт."
    return bot_text("registration_ok" if row[0] else "registration_wait")


def registration_reset_label(conn, uid, click_id):
    linked = conn.execute("""SELECT 1 FROM acquisition_clicks c JOIN users u ON u.id=c.uid
        WHERE c.id=? AND c.uid=? AND u.active=0 AND NOT EXISTS
        (SELECT 1 FROM retired_clicks r WHERE r.id=c.id)""", (click_id, uid)).fetchone()
    if not linked:
        return None
    registered, total, paid = access_progress(conn, uid)
    if registered and total < 20:
        return bot_text("recover_lost") if paid else bot_text("recover_new")
    return None


def recovery_button_label(uid, click_id):
    with closing(sqlite3.connect(DB)) as conn:
        return registration_reset_label(conn, uid, click_id)


def request_registration_reset(uid, click_id):
    with closing(sqlite3.connect(DB)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        if not registration_reset_label(conn, uid, click_id):
            return None
        token = secrets.token_hex(12)
        conn.execute("INSERT OR REPLACE INTO registration_resets VALUES (?,?,?)", (uid, token, click_id))
        return token


def resolve_registration_reset(uid, token, confirm, *, include_click=False):
    with closing(sqlite3.connect(DB)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT click_id FROM registration_resets WHERE uid=? AND token=?", (uid, token)).fetchone()
        if not row:
            return False
        conn.execute("DELETE FROM registration_resets WHERE uid=?", (uid,))
        if not confirm:
            return True
        if not registration_reset_label(conn, uid, row[0]):
            return False
        url_row = conn.execute("SELECT v FROM settings WHERE k='partner_url'").fetchone()
        if not url_row or not valid_url(url_row[0]):
            return False
        _, deposits, _ = current_deposits(conn, uid, reset_record(conn, uid))
        bonus = max(0, credit_balance(conn, uid) - int(deposits * 100))
        conn.execute("""INSERT OR REPLACE INTO access_resets SELECT ?,
            (SELECT COALESCE(MAX(rowid),0) FROM repeat_deposits),
            (SELECT COALESCE(MAX(rowid),0) FROM admin_debits),
            (SELECT COALESCE(MAX(rowid),0) FROM admin_credits),?""", (uid, bonus))
        conn.execute("INSERT OR IGNORE INTO retired_clicks SELECT id FROM acquisition_clicks WHERE uid=?", (uid,))
        conn.execute("""INSERT INTO previous_first_deposits(click_id,uid,amount,currency)
                        SELECT click_id,uid,amount,currency FROM first_deposit_receipts WHERE uid=?""", (uid,))
        conn.execute("DELETE FROM first_deposit_receipts WHERE uid=?", (uid,))
        record_event(conn, uid, "reset")
        conn.execute("UPDATE acquisition SET registered=0,deposited=0 WHERE uid=?", (uid,))
        conn.execute("""DELETE FROM partner_notices WHERE uid=? AND action IN
                        (SELECT id FROM acquisition_clicks WHERE uid=?)""", (uid, uid))
        click_id = secrets.token_hex(16)
        conn.execute("INSERT INTO acquisition_clicks VALUES (?,?)", (click_id, uid))
        url = tracked_url(url_row[0], click_id)
        return (url, click_id) if include_click else url
