import importlib.util
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("audit_history", Path(__file__).resolve().parents[1] / "scripts/audit-history.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class AuditTests(unittest.TestCase):
    def test_read_only_quality_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "history.db"
            with sqlite3.connect(file) as db:
                db.execute("CREATE TABLE rounds (round_id TEXT, multiplier REAL, observed_at TEXT, source TEXT)")
                rows = [
                    ("a", 1, "2026-01-01T00:00:00+00:00", "luckyjet_real"),
                    ("a", 1, "2026-01-01T00:00:00+00:00", "luckyjet_real"),
                    ("b", 2, "2026-01-01T00:10:00+00:00", "luckyjet_real"),
                    ("c", 2, "2026-01-01T00:05:00+00:00", "luckyjet_real"),
                    (None, 0, "bad", "luckyjet_real"),
                    ("d", 2, "2027-01-01T00:00:00+00:00", "luckyjet_real"),
                    ("demo", 2, "2026-01-01T00:00:00+00:00", "demo"),
                ]
                db.executemany("INSERT INTO rounds VALUES (?,?,?,?)", rows)
            before = file.read_bytes()
            result = mod.audit_history(file, now=datetime(2026, 2, 1, tzinfo=timezone.utc))
            expected = {"source_labelled_rows": 6, "other_source_rows": 1,
                        "duplicate_id_groups": 1, "excess_duplicate_rows": 1,
                        "invalid_rows": 2, "invalid_ids": 1, "invalid_values": 1,
                        "invalid_timestamps": 1, "future_timestamps": 1,
                        "valid_rows_before_deduplication": 4,
                        "out_of_order_rows": 1, "long_observation_intervals": 1,
                        "largest_flagged_interval_seconds": 600}
            for key, value in expected.items():
                self.assertEqual(result[key], value, key)
            self.assertEqual(file.read_bytes(), before)

    def test_simulation_is_never_verified(self):
        result = mod.audit_simulation({"simulation": {"history": [{}], "settled": 50, "history_resets": 2}})
        self.assertFalse(result["predictive_accuracy_verified"])
        self.assertTrue(result["history_shorter_than_settled_counter"])
        self.assertFalse(mod.audit_simulation({})["predictive_accuracy_verified"])

    def test_missing_db_does_not_create_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "missing.db"
            with self.assertRaises(sqlite3.Error):
                mod.audit_history(file)
            self.assertFalse(file.exists())


if __name__ == "__main__":
    unittest.main()
