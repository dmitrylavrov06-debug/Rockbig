"""Shared partner settings for the bot and the Web App."""
import sqlite3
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
        return row[0]
