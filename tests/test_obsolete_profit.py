import importlib.util
from pathlib import Path
import unittest
import sqlite3
from datetime import datetime, timezone

spec = importlib.util.spec_from_file_location("publisher", Path(__file__).resolve().parents[1] / "scripts/publish-round-view.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class ObsoleteProfitTests(unittest.TestCase):
    def test_fresh_simulation_has_no_seeded_profit(self):
        result = mod.simulate(None, 0, [], None, None, 0)
        self.assertNotIn("model_profit_cents", result)
        self.assertEqual(result["closed_net"], 0)
        self.assertEqual(result["balance"], mod.START_CENTS)

    def test_migration_preserves_other_state(self):
        old = mod.simulate(None, 0, [], None, None, 0)
        old.update(model_profit_cents=18412345, closed_net=12345, settled=3)
        result = mod.simulate({"simulation": old}, 0, [], None, None, 0)
        self.assertNotIn("model_profit_cents", result)
        self.assertEqual(result["closed_net"], 12345)
        self.assertEqual(result["settled"], 3)
        self.assertIn("model_profit_cents", old)

    def test_closed_cycle_keeps_actual_simulated_net(self):
        sim = mod.simulate(None, 0, [], None, None, 0)
        sim["balance"] = 0
        self.assertTrue(mod.close_cycle(sim, "2026-01-01", "test"))
        self.assertEqual(sim["closed_net"], -mod.START_CENTS)
        self.assertNotIn("model_profit_cents", sim)

    def test_update_migrates_without_new_rounds(self):
        with sqlite3.connect(":memory:") as db:
            db.execute("CREATE TABLE rounds (round_id TEXT, multiplier REAL, observed_at TEXT, source TEXT)")
            now = datetime.now(timezone.utc).isoformat()
            db.execute("INSERT INTO rounds VALUES (?,?,?,?)", ("a", 2, now, "luckyjet_real"))
            previous = mod.update(db, None)
            previous["simulation"]["model_profit_cents"] = 18400000
            migrated = mod.update(db, previous)
            self.assertIsNot(migrated, previous)
            self.assertNotIn("model_profit_cents", migrated["simulation"])
            self.assertEqual(migrated["average"], previous["average"])
            self.assertEqual(migrated["simulation"]["closed_net"], previous["simulation"]["closed_net"])
            self.assertIs(mod.update(db, migrated), migrated)


    def test_losing_cycles_are_not_selectively_removed(self):
        sim = mod.simulate(None, 0, [], None, None, 0)
        for i in range(5):
            sim["balance"] = 0
            mod.close_cycle(sim, "2026-01-01", str(i))
        self.assertEqual(len(sim["cycles"]), 5)
        self.assertEqual(sim["history_resets"], 0)
        self.assertEqual(sim["closed_net"], -5 * mod.START_CENTS)

    def test_recent_limit_is_outcome_neutral(self):
        sim = mod.simulate(None, 0, [], None, None, 0)
        for i in range(mod.CYCLE_VIEW_LIMIT + 3):
            sim["balance"] = 0 if i % 2 else mod.GOAL_CENTS
            mod.close_cycle(sim, "2026-01-01", str(i))
        self.assertEqual(len(sim["cycles"]), mod.CYCLE_VIEW_LIMIT)
        self.assertEqual(sim["cycles"][0]["number"], 4)
        self.assertEqual(sim["cycles"][-1]["number"], mod.CYCLE_VIEW_LIMIT + 3)

if __name__ == "__main__":
    unittest.main()
