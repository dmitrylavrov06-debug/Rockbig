"""Validate signed Telegram Login Widget payloads for standalone web login."""
import hashlib
import hmac
import time

def verify_login(payload, token, now=None):
    allowed={"id","first_name","last_name","username","photo_url","auth_date","hash"}
    if not isinstance(payload,dict) or set(payload)-allowed:
        raise ValueError("Invalid fields")
    if not all(isinstance(v,(str,int)) and not isinstance(v,bool) for v in payload.values()):
        raise ValueError("Invalid values")
    signature=str(payload.get("hash",""))
    message="\n".join(f"{k}={v}" for k,v in sorted(payload.items()) if k!="hash")
    key=hashlib.sha256(token.encode()).digest()
    expected=hmac.new(key,message.encode(),hashlib.sha256).hexdigest()
    if not hmac.compare_digest(signature,expected):
        raise ValueError("Invalid signature")
    age=(time.time() if now is None else now)-int(payload["auth_date"])
    if not 0<=age<=300:
        raise ValueError("Expired login")
    uid=int(payload["id"])
    if uid<=0:
        raise ValueError("Invalid user")
    return uid


def create_session(conn, uid, now=None):
    import secrets
    now=int(time.time() if now is None else now)
    conn.execute("CREATE TABLE IF NOT EXISTS web_sessions (digest TEXT PRIMARY KEY, uid INTEGER NOT NULL, expires INTEGER NOT NULL)")
    conn.execute("DELETE FROM web_sessions WHERE expires<=?",(now,))
    raw=secrets.token_urlsafe(32)
    conn.execute("INSERT INTO web_sessions VALUES(?,?,?)",(hashlib.sha256(raw.encode()).hexdigest(),uid,now+86400))
    return raw

def session_user(conn, raw, now=None):
    if not isinstance(raw,str) or not 40<=len(raw)<=100:
        return None
    now=int(time.time() if now is None else now)
    conn.execute("CREATE TABLE IF NOT EXISTS web_sessions (digest TEXT PRIMARY KEY, uid INTEGER NOT NULL, expires INTEGER NOT NULL)")
    row=conn.execute("SELECT uid FROM web_sessions WHERE digest=? AND expires>?",(hashlib.sha256(raw.encode()).hexdigest(),now)).fetchone()
    return row[0] if row else None

def revoke_session(conn, raw):
    if isinstance(raw,str) and 40<=len(raw)<=100:
        conn.execute("DELETE FROM web_sessions WHERE digest=?",(hashlib.sha256(raw.encode()).hexdigest(),))
