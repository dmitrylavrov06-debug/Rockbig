"""Shared partner settings for the bot and the Web App."""
import hashlib
import hmac
from pathlib import Path
import sqlite3
import re
import secrets
from contextlib import closing
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

DB = "/opt/luckyjet/data.db"
LUCKY_JET_URL = "https://r1wapac.com/v3/lucky-jet-updated?p=la44"


def postback_token(event):
    key = Path("/var/lib/luckyjet-admin/postback.key").read_bytes().strip()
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


def count_click(uid, expected):
    with closing(sqlite3.connect(DB)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT v FROM settings WHERE k='partner_url'").fetchone()
        if not conn.execute("SELECT 1 FROM users WHERE id=?", (uid,)).fetchone():
            raise PermissionError
        if not row or row[0] != expected or not valid_url(row[0]):
            raise ValueError
        conn.execute("""INSERT INTO settings(k,v) VALUES ('partner_clicks','1')
                        ON CONFLICT(k) DO UPDATE SET v=CAST(v AS INTEGER)+1""")
        click_id = secrets.token_hex(16)
        conn.execute("INSERT OR IGNORE INTO acquisition(uid,tag) VALUES (?,'direct')", (uid,))
        conn.execute("UPDATE acquisition SET opened=1,clicked=1 WHERE uid=?", (uid,))
        conn.execute("INSERT INTO acquisition_clicks VALUES (?,?)", (click_id,uid))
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
            CREATE TABLE IF NOT EXISTS acquisition_sources(tag TEXT PRIMARY KEY);
            CREATE TABLE IF NOT EXISTS acquisition(
                uid INTEGER PRIMARY KEY, tag TEXT NOT NULL, started INTEGER DEFAULT 0,
                opened INTEGER DEFAULT 0, clicked INTEGER DEFAULT 0,
                registered INTEGER DEFAULT 0, deposited INTEGER DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS first_deposit_receipts(
                uid INTEGER PRIMARY KEY, click_id TEXT NOT NULL, amount TEXT, currency TEXT
            );
            CREATE INDEX IF NOT EXISTS acquisition_tag ON acquisition(tag);
            CREATE TABLE IF NOT EXISTS acquisition_clicks(id TEXT PRIMARY KEY, uid INTEGER NOT NULL);
            INSERT OR IGNORE INTO acquisition_sources VALUES ('direct');
        """)
        # Apply this campaign once so later edits from /admin survive reinstallations.
        seeded = conn.execute("INSERT OR IGNORE INTO settings(k,v) VALUES ('campaign_la44_initialized','1')")
        if seeded.rowcount:
            conn.execute("INSERT OR REPLACE INTO settings(k,v) VALUES ('partner_url',?)", (LUCKY_JET_URL,))


def create_source(tag):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,60}", tag):
        raise ValueError
    with closing(sqlite3.connect(DB)) as conn, conn:
        conn.execute("INSERT OR IGNORE INTO acquisition_sources VALUES (?)", (tag,))


def visit(uid, *, start_tag=None):
    with closing(sqlite3.connect(DB)) as conn, conn:
        known = conn.execute("SELECT tag FROM acquisition_sources WHERE tag=?", (start_tag,)).fetchone()
        conn.execute("INSERT OR IGNORE INTO acquisition(uid,tag) VALUES (?,?)",
                     (uid, known[0] if known else "direct"))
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


def conversion(click_id, event, amount=None, currency=None):
    field = {"registration":"registered", "first_deposit":"deposited"}[event]
    with closing(sqlite3.connect(DB)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT uid FROM acquisition_clicks WHERE id=?", (click_id,)).fetchone()
        if row is None:
            return False
        uid = row[0]
        if event == "first_deposit":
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
            if code == "USD" and amount is not None and amount >= 20:
                conn.execute("UPDATE users SET active=1 WHERE id=?", (uid,))
        conn.execute(f"UPDATE acquisition SET {field}=1 WHERE uid=?", (uid,))
        return True

