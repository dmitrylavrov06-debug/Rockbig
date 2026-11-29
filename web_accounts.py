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
    if not isinstance(password,str) or not 12<=len(password)<=128:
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
