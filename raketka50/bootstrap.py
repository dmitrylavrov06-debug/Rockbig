"""Initialize only the independent Telegram state."""
import json
import os
import sqlite3
import sys
from pathlib import Path
from contextlib import closing
import partner


def initialize(info):
    path = Path(partner.DB)
    if path.exists():
        raise RuntimeError("База уже существует")
    with closing(sqlite3.connect(path)) as c, c:
        c.executescript("""
            CREATE TABLE users(id INTEGER PRIMARY KEY,active INTEGER DEFAULT 0);
            CREATE TABLE settings(k TEXT PRIMARY KEY,v TEXT);
            CREATE TABLE site_text_override(key TEXT PRIMARY KEY,value TEXT NOT NULL);
        """)
        seen = set()
        for key, value in info['texts'].items():
            field=key.removeprefix('ru.bot.')
            if not key.startswith('ru.bot.') or field not in partner.BOT_COPY or field.startswith('welcome_') or field in ('registration_wait', 'app_message', 'registered_title', 'registered_info', 'recover_ready'):
                continue
            try:
                partner.validate_bot_text(field, value)
            except (ValueError, UnicodeError):
                continue
            if field in partner.BOT_MENU_KEYS:
                if value in seen:
                    continue
                seen.add(value)
            if value != partner.BOT_COPY[field][1]:
                c.execute("INSERT INTO site_text_override VALUES(?,?)", (key,value))
    partner.initialize()
    if info['link']:
        partner.configure(info['link'])
    for key,(_,value,_) in partner.BOT_COPY.items():
        partner.validate_bot_text(key,value)
    if partner.PROMO_CODE not in partner.render_bot_stage_copy(partner.stage_text(False,0,False)):
        raise ValueError("Ошибка приветствия")


if __name__=='__main__':
    os.umask(0o077)
    initialize(json.load(sys.stdin))
