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
