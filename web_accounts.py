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
    return conn.execute("INSERT INTO site_accounts(login,salt,digest) VALUES(?,?,?)",(login,salt.hex(),digest)).lastrowid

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

def onboarding(conn, account_id):
    conn.execute("""CREATE TABLE IF NOT EXISTS site_partner_accounts(
        account_id INTEGER PRIMARY KEY, click_id TEXT UNIQUE NOT NULL, registered INTEGER DEFAULT 0)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS site_partner_deposits(
        account_id INTEGER, receipt TEXT, cents INTEGER NOT NULL, at TEXT DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY(account_id,receipt))""")
    lookup="SELECT click_id,registered FROM site_partner_accounts WHERE account_id=?"
    row=conn.execute(lookup,(account_id,)).fetchone()
    if row is None:
        conn.execute("INSERT OR IGNORE INTO site_partner_accounts(account_id,click_id) VALUES (?,?)",
                     (account_id,secrets.token_hex(16)))
        row=conn.execute(lookup,(account_id,)).fetchone()
    click,registered=row
    total,=conn.execute("SELECT coalesce(sum(cents),0) FROM site_partner_deposits WHERE account_id=?", (account_id,)).fetchone()
    return click,dict(registered=bool(registered), cents=total, active=bool(registered and total>=2000))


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
