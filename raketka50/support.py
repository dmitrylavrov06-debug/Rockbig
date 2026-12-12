import sqlite3
import re
from contextlib import contextmanager

@contextmanager
def db():
    c = sqlite3.connect("/var/lib/raketka50/data.db", timeout=10)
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
            rows=c.execute("SELECT id,uid,substr(message,1,160) FROM support_tickets WHERE reply IS NULL AND delivered<>-2 ORDER BY id LIMIT 10").fetchall()
        return "🎧 Открытые обращения\n\n"+("\n\n".join(f"#{i} · /user_{u}\n{m}\n/ticket_{i}" for i,u,m in rows) or "Нет открытых обращений.")
    if command == "/support_stats":
        with db() as c:
            total, opened, answered, closed = c.execute("SELECT count(*),count(CASE WHEN reply IS NULL AND delivered<>-2 THEN 1 END),count(reply),count(CASE WHEN delivered=-2 THEN 1 END) FROM support_tickets").fetchone()
        return f"Всего: {total}\nОткрыто: {opened}\nС ответом: {answered}\nЗакрыто: {closed}"
    m=re.fullmatch(r"/close_(\d{1,18})",command)
    if m:
        with db() as c:
            changed=c.execute("UPDATE support_tickets SET delivered=-2,notified=1 WHERE id=? AND reply IS NULL AND delivered<>-2",(int(m[1]),)).rowcount
        return "Обращение закрыто." if changed else "Обращение уже обработано или не найдено."
    m=re.fullmatch(r"/tickets_(\d{1,18})",command)
    if m:
        with db() as c:
            rows=c.execute("SELECT id,created,reply,delivered FROM support_tickets WHERE uid=? ORDER BY id DESC LIMIT 20",(int(m[1]),)).fetchall()
        return "История обращений\n"+("\n".join(f"/ticket_{i} · {at} · "+("закрыто" if d==-2 else "с ответом" if r else "открыто") for i,at,r,d in rows) or "Нет обращений.")
    m=re.fullmatch(r"/ticket_(\d{1,18})",command)
    if m:
        with db() as c:
            row=c.execute("SELECT uid,message,reply,delivered FROM support_tickets WHERE id=?",(int(m[1]),)).fetchone()
        if not row: return "Обращение не найдено."
        return f"Обращение #{m[1]} · /user_{row[0]}\n\n{row[1]}\n\n"+(f"Ответ: {row[2]}\nСтатус доставки: {row[3]}" if row[2] else "Закрыто без ответа." if row[3]==-2 else f"Для ответа: /reply_{m[1]} текст ответа")
    m=re.fullmatch(r"/reply_(\d{1,18})\s+(.{1,1200})",command,re.S)
    if m:
        with db() as c:
            changed=c.execute("UPDATE support_tickets SET reply=? WHERE id=? AND reply IS NULL AND delivered<>-2",(m[2],int(m[1]))).rowcount
        return "Ответ поставлен в очередь доставки." if changed else "Обращение не найдено или уже обработано."
    return None

def pending(kind):
    with db() as c:
        if kind=="notice":
            return c.execute("SELECT id,uid,message FROM support_tickets WHERE notified=0 AND delivered<>-2 ORDER BY id LIMIT 10").fetchall()
        return c.execute("SELECT id,uid,reply FROM support_tickets WHERE reply IS NOT NULL AND delivered=0 ORDER BY id LIMIT 10").fetchall()

def mark(id,kind,value=1):
    column="notified" if kind=="notice" else "delivered"
    with db() as c:
        c.execute(f"UPDATE support_tickets SET {column}=? WHERE id=?",(value,id))

def claim_notice(ticket):
    with db() as c:
        return c.execute("UPDATE support_tickets SET notified=1 WHERE id=? AND notified=0 AND delivered<>-2",(ticket,)).rowcount == 1

def actions(ticket):
    with db() as c:
        row=c.execute("SELECT uid,reply,delivered FROM support_tickets WHERE id=?",(ticket,)).fetchone()
    if not row:
        return None
    uid,reply,delivered=row
    rows=[]
    if reply is None and delivered!=-2:
        rows.append([{"text":"Ответить","callback_data":f"/reply_{ticket}"},{"text":"Закрыть","callback_data":f"/close_{ticket}"}])
    rows.append([{"text":"Профиль","callback_data":f"/user_{uid}"},{"text":"История","callback_data":f"/tickets_{uid}"}])
    return {"inline_keyboard":rows}

def web_pending(sender):
    with db() as c:
        c.execute("CREATE TABLE IF NOT EXISTS support_notice(message INTEGER PRIMARY KEY, status INTEGER DEFAULT 0)")
        exists=c.execute("SELECT count(*) FROM sqlite_master WHERE type='table' AND name IN ('support_chat','support_message')").fetchone()[0]
        if exists!=2:
            return []
        return c.execute("""SELECT m.id,m.chat,s.uid FROM support_notice n
            JOIN support_message m ON m.id=n.message JOIN support_chat s ON s.id=m.chat
            WHERE n.status=0 AND m.sender=? ORDER BY m.id LIMIT 10""",(sender,)).fetchall()

def web_claim(mid):
    with db() as c:
        return c.execute("UPDATE support_notice SET status=2 WHERE message=? AND status=0",(mid,)).rowcount==1

def web_mark(mid,status):
    with db() as c:
        c.execute("UPDATE support_notice SET status=? WHERE message=?",(status,mid))
