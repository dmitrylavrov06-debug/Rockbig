"""Shared partner settings for the bot and the Web App."""
import sqlite3
import re
import secrets
from contextlib import closing
from urllib.parse import urlsplit

DB = "/opt/luckyjet/data.db"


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
        if not conn.execute("SELECT 1 FROM users WHERE id=? AND active=1", (uid,)).fetchone():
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
            CREATE INDEX IF NOT EXISTS acquisition_tag ON acquisition(tag);
            CREATE TABLE IF NOT EXISTS acquisition_clicks(id TEXT PRIMARY KEY, uid INTEGER NOT NULL);
            INSERT OR IGNORE INTO acquisition_sources VALUES ('direct');
        """)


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


def conversion(click_id, event):
    field = {"registration":"registered", "first_deposit":"deposited"}[event]
    with closing(sqlite3.connect(DB)) as conn, conn:
        row = conn.execute("SELECT uid FROM acquisition_clicks WHERE id=?", (click_id,)).fetchone()
        if row is None:
            return False
        conn.execute(f"UPDATE acquisition SET {field}=1 WHERE uid=?", (row[0],))
        return True
