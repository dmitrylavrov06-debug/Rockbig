import importlib.util
import json
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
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
            self.assertEqual(data["highs"]["all"]["multiplier"],101.0)
            self.assertEqual(data["highs"]["today"]["multiplier"],101.0)
            self.assertEqual(data["observations"][0]["observation_id"],101)
            self.assertFalse(data["operator_verified"])
            self.assertEqual(p.snapshot(db,now+timedelta(seconds=121))["status"],"stale")
            target=Path(d)/"latest.json"
            p.publish(data,target)
            self.assertEqual(json.loads(target.read_text()),data)
            self.assertEqual(target.stat().st_mode & 0o777,0o640)

    def test_reference_replay(self):
        now=datetime(2026,12,8,12,tzinfo=timezone.utc)
        rows=[(i, 10.0 if i<=20 else 1.01, (now-timedelta(seconds=30*(31-i))).isoformat()) for i in range(1,31)]
        result=p.model_snapshot(rows,now)[0]
        self.assertEqual(result,p.model_snapshot(rows,now)[0])
        self.assertEqual(result["settled"],29)
        trades={r["observation_id"]:r for r in result["history"]}
        _, plan = p.model_snapshot(rows[:20], now)
        self.assertEqual(plan["observation_id"], 20)
        for key in ("target", "stake"):
            self.assertEqual(plan[key], trades[21][key])
        self.assertTrue(trades[21]["elevated"])
        self.assertTrue(6000<=trades[21]["target"]<=20000)
        self.assertEqual(trades[22]["stake"],min(p.LIMIT,trades[21]["stake"]*2))
        self.assertLess(trades[21]["net"],0)
        self.assertNotIn("pending",result)
        self.assertEqual(result["total_net"],result["closed_net"]+result["balance"]-p.START)
        self.assertEqual(p.model_snapshot([],now)[0]["balance"],p.START)
        gaprows=[(1,3.0,(now-timedelta(seconds=1000)).isoformat()),(2,1.01,now.isoformat())]
        self.assertEqual(p.model_snapshot(gaprows,now)[0]["skipped"],1)

    def test_all_time_win_survives_day_change_and_history_limit(self):
        now = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)
        yesterday = now - timedelta(days=1)
        rows = [(1, 100, yesterday.isoformat()), (2, 100, (yesterday + timedelta(seconds=30)).isoformat())]
        for seq in range(3, 40):
            rows.append((seq, 2, (now - timedelta(seconds=30*(40-seq))).isoformat()))
        # Largest coefficient follows a gap, so this observation has no settled win.
        rows.append((40, 800, (now + timedelta(hours=1)).isoformat()))
        replay, _ = p.model_snapshot(rows, now + timedelta(hours=1))
        self.assertEqual(replay["best_all"]["observation_id"], 2)
        self.assertEqual(replay["best_all"]["net"], 99000)
        self.assertGreater(replay["best_all"]["net"], replay["best_day"]["net"])
        self.assertNotIn(2, [row["observation_id"] for row in replay["history"]])
        self.assertIsNone(p.model_snapshot([], now)[0]["best_all"])

    def test_history_reset_marker_survives_the_twenty_cycle_window(self):
        now = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)
        # Nine losing stakes exhaust the initial balance. A 200x win closes a profit cycle.
        values = [1] + ([1]*9 + [200])*3 + [200]*22
        rows = [(i, value, (now-timedelta(seconds=len(values)-i)).isoformat())
                for i, value in enumerate(values, 1)]
        with patch.object(p, "reference_pick", return_value=(20000, False)):
            replay, _ = p.model_snapshot(rows, now)
        self.assertEqual(replay["loss_cycles"], 3)
        self.assertEqual(replay["cycle_history_start"], 5)
        self.assertEqual(replay["closed_cycles"], 28)
        self.assertEqual(len(replay["cycles"]), 20)
        self.assertGreater(replay["cycles"][-1]["number"], replay["cycle_history_start"])
        self.assertIsNotNone(replay["best_all"])

    def test_missing_db_not_created(self):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/"missing.db"
            with self.assertRaises(sqlite3.Error):
                p.snapshot(db)
            self.assertFalse(db.exists())

if __name__=="__main__":
    unittest.main()
