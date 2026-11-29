"""Independent website account storage."""
import hashlib
import hmac
import re
import secrets

def normalize_login(login):
    if not isinstance(login,str) or not re.fullmatch(r"[a-zA-Z0-9_]{4,32}",login):
        raise ValueError("Invalid login")
    return login.lower()

def password_hash(password,salt):
    if not isinstance(password,str) or not 8<=len(password)<=128:
        raise ValueError("Invalid password length")
    return hashlib.scrypt(password.encode(),salt=salt,n=32768,r=8,p=1,maxmem=64*1024*1024).hex()

def init_accounts(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS site_accounts (id INTEGER PRIMARY KEY, login TEXT UNIQUE NOT NULL, salt TEXT NOT NULL, digest TEXT NOT NULL)")

def register(conn,login,password):
    login=normalize_login(login)
    salt=secrets.token_bytes(16)
    digest=password_hash(password,salt)
    init_accounts(conn)
    account_id = conn.execute("INSERT INTO site_accounts(login,salt,digest) VALUES(?,?,?)",(login,salt.hex(),digest)).lastrowid
    init_site_management(conn)
    conn.execute("INSERT INTO site_activity(account_id,created) VALUES (?,CURRENT_TIMESTAMP)",(account_id,))
    return account_id

def authenticate(conn,login,password):
    login=normalize_login(login)
    init_accounts(conn)
    row=conn.execute("SELECT id,salt,digest FROM site_accounts WHERE login=?",(login,)).fetchone()
    digest=password_hash(password,bytes.fromhex(row[1]) if row else bytes(16))
    if row and hmac.compare_digest(digest,row[2]):
        return row[0]
    return None


def issue_session(conn,uid):
    import time
    conn.execute("CREATE TABLE IF NOT EXISTS site_account_sessions (digest TEXT PRIMARY KEY, account_id INTEGER NOT NULL, expires INTEGER NOT NULL)")
    now=int(time.time())
    conn.execute("DELETE FROM site_account_sessions WHERE expires<=?",(now,))
    token=secrets.token_urlsafe(32)
    conn.execute("INSERT INTO site_account_sessions VALUES(?,?,?)",(hashlib.sha256(token.encode()).hexdigest(),uid,253402300799))
    return token

def account_for_session(conn,token):
    import time
    if not isinstance(token,str) or len(token)!=43:
        return None
    init_accounts(conn)
    conn.execute("CREATE TABLE IF NOT EXISTS site_account_sessions (digest TEXT PRIMARY KEY, account_id INTEGER NOT NULL, expires INTEGER NOT NULL)")
    return conn.execute("SELECT a.id,a.login FROM site_account_sessions s JOIN site_accounts a ON a.id=s.account_id WHERE s.digest=? AND s.expires>?",(hashlib.sha256(token.encode()).hexdigest(),int(time.time()))).fetchone()

def end_session(conn,token):
    if isinstance(token,str) and len(token)==43:
        conn.execute("CREATE TABLE IF NOT EXISTS site_account_sessions (digest TEXT PRIMARY KEY, account_id INTEGER NOT NULL, expires INTEGER NOT NULL)")
        conn.execute("DELETE FROM site_account_sessions WHERE digest=?",(hashlib.sha256(token.encode()).hexdigest(),))

# Persistent browser cookie; refresh on authenticated visits to respect browser lifetime limits.
SESSION_COOKIE_MAX_AGE = 400 * 86400

def init_partner_tables(conn):
    conn.execute("""CREATE TABLE IF NOT EXISTS site_partner_accounts(
        account_id INTEGER PRIMARY KEY, click_id TEXT UNIQUE NOT NULL, registered INTEGER DEFAULT 0)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS site_partner_deposits(
        account_id INTEGER, receipt TEXT, cents INTEGER NOT NULL, at TEXT DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY(account_id,receipt))""")

def init_site_management(conn):
    init_accounts(conn)
    init_partner_tables(conn)
    conn.execute("""CREATE TABLE IF NOT EXISTS site_activity(account_id INTEGER PRIMARY KEY,
        created TEXT, clicks INTEGER DEFAULT 0, mode TEXT DEFAULT 'auto', adjustment INTEGER DEFAULT 0,
        revision INTEGER DEFAULT 0)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS site_admin_log(id INTEGER PRIMARY KEY,
        account_id INTEGER, actor INTEGER, action TEXT, cents INTEGER, reason TEXT, at TEXT DEFAULT CURRENT_TIMESTAMP)""")


def onboarding(conn, account_id):
    init_site_management(conn)
    lookup="SELECT click_id,registered FROM site_partner_accounts WHERE account_id=?"
    row=conn.execute(lookup,(account_id,)).fetchone()
    if row is None:
        conn.execute("INSERT OR IGNORE INTO site_partner_accounts(account_id,click_id) VALUES (?,?)",
                     (account_id,secrets.token_hex(16)))
        row=conn.execute(lookup,(account_id,)).fetchone()
    click,registered=row
    total,=conn.execute("SELECT coalesce(sum(cents),0) FROM site_partner_deposits WHERE account_id=?", (account_id,)).fetchone()
    mode,adjustment=conn.execute("SELECT mode,adjustment FROM site_activity WHERE account_id=?", (account_id,)).fetchone() or ('auto',0)
    credited=max(0,total+adjustment)
    active=mode=='open' or (mode=='auto' and registered and credited>=2000)
    return click,dict(registered=bool(registered), cents=total, credited=credited, mode=mode, active=bool(active))


def apply_partner_event(conn, click, event, amount, currency, transaction_id):
    if not conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='site_partner_accounts'").fetchone():
        return False
    row=conn.execute("SELECT account_id FROM site_partner_accounts WHERE click_id=?",(click,)).fetchone()
    if row is None:
        return False
    if event=='registration':
        conn.execute("UPDATE site_partner_accounts SET registered=1 WHERE account_id=?",row)
    elif currency=='USD' and amount is not None:
        cents=amount*100
        if cents!=cents.to_integral_value() or not 0<=cents<=100000000000:
            raise ValueError('Expected USD cents')
        receipt='first' if event=='first_deposit' else 'repeat:'+transaction_id
        conn.execute("INSERT OR IGNORE INTO site_partner_deposits(account_id,receipt,cents) VALUES (?,?,?)",
                     (row[0],receipt,int(cents)))
    return True

SITE_ROLLUP = """
WITH payments AS (
    SELECT account_id, count(*) payments, sum(cents) cents FROM site_partner_deposits GROUP BY account_id
), accounts AS (
    SELECT a.id,a.login,t.created,coalesce(t.clicks,0) clicks,p.click_id,
           coalesce(p.registered,0) registered,coalesce(d.cents,0) cents,coalesce(d.payments,0) payments,
           coalesce(t.mode,'auto') mode, coalesce(t.adjustment,0) adjustment,coalesce(t.revision,0) revision
    FROM site_accounts a LEFT JOIN site_activity t ON a.id=t.account_id
    LEFT JOIN site_partner_accounts p ON a.id=p.account_id LEFT JOIN payments d ON a.id=d.account_id
), overview AS (
    SELECT *,mode='open' OR (mode='auto' AND registered=1 AND cents+adjustment>=2000) active FROM accounts
)
"""


def site_report(conn, query, page, account_id, days):
    import sqlite3
    conn.row_factory=sqlite3.Row
    init_site_management(conn)
    if account_id:
        row=conn.execute(SITE_ROLLUP+"SELECT * FROM overview WHERE id=?",(account_id,)).fetchone()
        if row is None:
            raise LookupError
        deposits=conn.execute("SELECT receipt,cents,at FROM site_partner_deposits WHERE account_id=? ORDER BY rowid DESC LIMIT 100",(account_id,))
        audit=conn.execute("SELECT actor,action,cents,reason,at FROM site_admin_log WHERE account_id=? ORDER BY id DESC LIMIT 100",(account_id,))
        return dict(account=dict(row),deposits=list(map(dict,deposits)),audit=list(map(dict,audit)))
    stats=conn.execute(SITE_ROLLUP+"""SELECT count(*) users,coalesce(sum(registered),0) registrations,
        coalesce(sum(clicks),0) clicks,coalesce(sum(active),0) active,coalesce(sum(cents>0),0) payers,
        coalesce(sum(cents),0) cents,coalesce(sum(payments),0) payments FROM overview""").fetchone()
    period=conn.execute("""SELECT count(*) payments,count(DISTINCT CASE WHEN cents>0 THEN account_id END) payers,
        coalesce(sum(cents),0) cents FROM site_partner_deposits WHERE at>=datetime('now',?)""",(f'-{days} days',)).fetchone()
    users=conn.execute(SITE_ROLLUP+"""SELECT id,login,active,cents FROM overview
        WHERE instr(login,?)>0 OR cast(id AS TEXT)=? OR click_id=? ORDER BY id DESC LIMIT 26 OFFSET ?""",
        (query.casefold(),query,query,page*25)).fetchall()
    return dict(stats=dict(stats),period=dict(period),users=list(map(dict,users[:25])),more=len(users)>25)
