import sqlite3
import unittest
import web_accounts as a

class AccountsTest(unittest.TestCase):
    def test_registration_session_and_logout(self):
        with sqlite3.connect(":memory:") as conn:
            uid=a.register(conn,"Example_1","long-password-123")
            self.assertEqual(a.authenticate(conn,"EXAMPLE_1","long-password-123"),uid)
            self.assertIsNone(a.authenticate(conn,"Example_1","wrong-password-123"))
            self.assertIsNone(a.authenticate(conn,"missing_user","long-password-123"))
            with self.assertRaises(sqlite3.IntegrityError):
                a.register(conn,"example_1","another-password")
            token=a.issue_session(conn,uid)
            self.assertEqual(a.account_for_session(conn,token),(uid,"example_1"))
            self.assertEqual(conn.execute("SELECT expires FROM site_account_sessions").fetchone()[0],253402300799)
            self.assertIsNone(a.account_for_session(conn,"x"*43))
            a.end_session(conn,token)
            self.assertIsNone(a.account_for_session(conn,token))
    def test_validation(self):
        for login in ("abc","a/bcd","имя1"):
            with self.assertRaises(ValueError):
                a.normalize_login(login)
        with self.assertRaises(ValueError):
            a.password_hash("1234567",bytes(16))
        digest = a.password_hash("12345678", bytes(16))
        self.assertRegex(digest, r"\A[0-9a-f]{128}\Z")
