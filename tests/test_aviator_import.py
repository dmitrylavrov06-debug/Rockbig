import importlib.util
import json
import tempfile
import unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path

spec = importlib.util.spec_from_file_location("aviator_import", Path(__file__).resolve().parents[1] / "scripts/import-aviator-history.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class AviatorImportTest(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 7, 16, 0, tzinfo=timezone.utc)
        self.row = {"id": "r1", "status": "completed", "multiplier": 2.1, "completed_at": self.now.isoformat()}
        self.data = {"game": "aviator", "mode": "real", "operator": "test", "room": "room", "rounds": [self.row.copy()]}
    def normalize(self):
        return module.normalize(self.data, "test", "room", self.now)
    def test_dedup_and_order(self):
        self.data["rounds"] += [self.row.copy(), dict(self.row, id="r0", completed_at=(self.now-timedelta(minutes=1)).isoformat())]
        result = self.normalize()
        self.assertEqual(result["rounds"], [["r1", 2.1], ["r0", 2.1]])
        self.assertEqual(result["updated_at"], self.now.isoformat())
    def test_rejections(self):
        for key, value in [("mode", "demo"), ("room", "other"), ("game", "luckyjet")]:
            original = self.data[key]
            self.data[key] = value
            with self.assertRaises(ValueError):
                self.normalize()
            self.data[key] = original
        for change in [{"status":"open"}, {"multiplier": True}, {"multiplier": float("nan")}, {"completed_at":(self.now+timedelta(seconds=1)).isoformat()}]:
            self.data["rounds"] = [dict(self.row, **change)]
            with self.assertRaises(ValueError):
                self.normalize()
        self.data["rounds"] = [self.row, dict(self.row, multiplier=3)]
        with self.assertRaises(ValueError):
            self.normalize()
    def test_publish(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "round-view.json"
            snapshot = self.normalize()
            module.publish(snapshot, path)
            self.assertEqual(json.loads(path.read_text()), snapshot)
            for modified in [dict(snapshot, room="other"), dict(snapshot, updated_at=(self.now-timedelta(seconds=1)).isoformat()), dict(snapshot, rounds=[["r1", 9.0]])]:
                with self.assertRaises(ValueError):
                    module.publish(modified, path)
                self.assertEqual(json.loads(path.read_text()), snapshot)

if __name__ == "__main__":
    unittest.main()
