import hashlib
import hmac
import sqlite3
import unittest
from web_login import verify_login, create_session, session_user, revoke_session

class LoginTests(unittest.TestCase):
    def test_signature(self):
        token="test-token"
        p={"id":123,"auth_date":1000,"first_name":"Test"}
        msg="\n".join(f"{k}={v}" for k,v in sorted(p.items()))
        p["hash"]=hmac.new(hashlib.sha256(token.encode()).digest(),msg.encode(),hashlib.sha256).hexdigest()
        self.assertEqual(verify_login(p,token,1100),123)
        with self.assertRaises(ValueError):
            verify_login(p,token,1400)
        p["id"]=456
        with self.assertRaises(ValueError):
            verify_login(p,token,1100)

    def test_session(self):
        with sqlite3.connect(":memory:") as c:
            raw=create_session(c,123,1000)
            self.assertEqual(session_user(c,raw,1001),123)
            self.assertIsNone(session_user(c,raw,87400))
            self.assertIsNone(session_user(c,"x"*43,1001))
            revoke_session(c,raw)
            self.assertIsNone(session_user(c,raw,1001))

if __name__=="__main__":
    unittest.main()
