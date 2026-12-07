import importlib.util
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from datetime import datetime, timezone, timedelta
from pathlib import Path

spec = importlib.util.spec_from_file_location("publisher", Path(__file__).resolve().parents[1]/"scripts/publish-aviator-history.py")
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)

class ExportTests(unittest.TestCase):
    def test_snapshot_and_stale(self):
        with tempfile.TemporaryDirectory() as d:
            db = Path(d)/"aviator.db"
            now = datetime(2026,12,7,23,30,tzinfo=timezone.utc)
            with closing(sqlite3.connect(db)) as c:
                c.execute("CREATE TABLE observations(seq INTEGER PRIMARY KEY, multiplier REAL, observed_at TEXT, source TEXT)")
                c.commit()
                self.assertEqual(p.snapshot(db,now)["status"],"empty")
                c.executemany("INSERT INTO observations VALUES(?,?,?,?)", [(i, float(i), now.isoformat(), p.SOURCE) for i in range(1,102)])
                c.execute("INSERT INTO observations VALUES(?,?,?,?)",(102,9999,now.isoformat(),"demo"))
                c.commit()
            data=p.snapshot(db,now)
            self.assertEqual(data["status"],"recent")
            self.assertEqual(data["total_observations"],101)
            self.assertEqual(len(data["observations"]),100)
            self.assertEqual(data["statistics"]["average"],51.5)
            self.assertEqual(data["all_average"],51.0)
            self.assertEqual(data["model_check"]["count"],90)
            self.assertEqual(data["model_check"]["entries"][0]["observation_id"],101)
            self.assertEqual(data["model_check"]["entries"][0]["actual"],101.0)
            self.assertEqual(data["model_check"]["entries"][0]["estimate"],51.0)
            self.assertEqual(data["highs"]["all"]["multiplier"],101.0)
            self.assertEqual(data["highs"]["today"]["multiplier"],101.0)
            self.assertEqual(data["observations"][0]["observation_id"],101)
            self.assertFalse(data["operator_verified"])
            self.assertEqual(p.snapshot(db,now+timedelta(seconds=121))["status"],"stale")
            target=Path(d)/"latest.json"
            p.publish(data,target)
            self.assertEqual(json.loads(target.read_text()),data)
            self.assertEqual(target.stat().st_mode & 0o777,0o640)

    def test_missing_db_not_created(self):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/"missing.db"
            with self.assertRaises(sqlite3.Error):
                p.snapshot(db)
            self.assertFalse(db.exists())

if __name__=="__main__":
    unittest.main()
