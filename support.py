import sqlite3
import re
from contextlib import contextmanager

@contextmanager
def db():
    c = sqlite3.connect("/opt/luckyjet/data.db", timeout=10)
    try:
        c.execute("""CREATE TABLE IF NOT EXISTS support_tickets(
            id INTEGER PRIMARY KEY, uid INTEGER NOT NULL, message TEXT NOT NULL,
            created TEXT DEFAULT CURRENT_TIMESTAMP, notified INTEGER DEFAULT 0,
            reply TEXT, delivered INTEGER DEFAULT 0)""")
        yield c
        c.commit()
    finally:
        c.close()

def submit(uid, message):
    with db() as c:
        c.execute("BEGIN IMMEDIATE")
        if c.execute("SELECT count(*) FROM support_tickets WHERE uid=? AND created>=datetime('now','-1 hour')",(uid,)).fetchone()[0]>=5:
            return None
        return c.execute("INSERT INTO support_tickets(uid,message) VALUES (?,?)",(uid,message)).lastrowid

def report(command):
    if command in ("🎧 Поддержка","/support"):
        with db() as c:
            rows=c.execute("SELECT id,uid,substr(message,1,160) FROM support_tickets WHERE reply IS NULL ORDER BY id LIMIT 10").fetchall()
        return "🎧 Открытые обращения\n\n"+("\n\n".join(f"#{i} · /user_{u}\n{m}\n/ticket_{i}" for i,u,m in rows) or "Нет открытых обращений.")
    m=re.fullmatch(r"/ticket_(\d{1,18})",command)
    if m:
        with db() as c:
            row=c.execute("SELECT uid,message,reply,delivered FROM support_tickets WHERE id=?",(int(m[1]),)).fetchone()
        if not row: return "Обращение не найдено."
        return f"Обращение #{m[1]} · /user_{row[0]}\n\n{row[1]}\n\n"+(f"Ответ: {row[2]}\nСтатус доставки: {row[3]}" if row[2] else f"Для ответа: /reply_{m[1]} текст ответа")
    m=re.fullmatch(r"/reply_(\d{1,18})\s+(.{1,1200})",command,re.S)
    if m:
        with db() as c:
            changed=c.execute("UPDATE support_tickets SET reply=? WHERE id=? AND reply IS NULL",(m[2],int(m[1]))).rowcount
        return "Ответ поставлен в очередь доставки." if changed else "Обращение не найдено или уже обработано."
    return None

def pending(kind):
    with db() as c:
        if kind=="notice":
            return c.execute("SELECT id,uid,message FROM support_tickets WHERE notified=0 ORDER BY id LIMIT 10").fetchall()
        return c.execute("SELECT id,uid,reply FROM support_tickets WHERE reply IS NOT NULL AND delivered=0 ORDER BY id LIMIT 10").fetchall()

def mark(id,kind,value=1):
    column="notified" if kind=="notice" else "delivered"
    with db() as c:
        c.execute(f"UPDATE support_tickets SET {column}=? WHERE id=?",(value,id))
