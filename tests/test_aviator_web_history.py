import ast
import json
import tempfile
import unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import partner

# Exercise the actual route body without loading unrelated Telegram configuration.
class HistoryTest(unittest.TestCase):
    def test_route(self):
        source=Path(__file__).resolve().parents[1]/"main.py"
        names = {"aviator_snapshot", "aviator_round_view", "aviator_cycle_log", "dashboard_data"}
        nodes = [n for n in ast.parse(source.read_text()).body if isinstance(n, ast.FunctionDef) and n.name in names]
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/"latest.json"
            ns={"Path":lambda _:f, "json":json, "website_uid":SimpleNamespace(get=lambda:None),
                "partner":SimpleNamespace(game_partner_url=partner.game_partner_url, stage=Mock(return_value={}))}
            exec(compile(ast.Module(body=nodes,type_ignores=[]),str(source),"exec"),ns)
            route=ns["aviator_snapshot"]
            self.assertEqual(route()["status"],"unavailable")
            now=datetime.now(timezone.utc)
            row={"observation_id":1,"multiplier":2.5,"observed_at":(now-timedelta(seconds=1)).isoformat(),"private":"excluded"}
            data={"schema_version":1,"game":"aviator","source":"aviator_ui_observed","operator_verified":False,"complete_history":False,"prediction":False,"status":"recent","generated_at":now.isoformat(),"total_observations":1,"observations":[row]}
            data["all_average"]=2.5
            data["highs"]={"today":row,"all":row}
            f.write_text(json.dumps(data))
            result=route()
            self.assertEqual(result["status"],"recent")
            self.assertNotIn("private",result["observations"][0])
            self.assertEqual(result["all_average"],2.5)
            self.assertNotIn("private",result["highs"]["all"])
            data["mini_app_plan"] = dict(observation_id=1, target=250, stake=1000)
            data["reference_replay"] = dict(method="luckyjet_reference_replay_v1", mode="retrospective",
                currency="virtual_units", observations=1, balance=100000, settled=0, wins=0, skipped=0,
                closed_cycles=0, loss_cycles=0, closed_net=0, total_net=0, cycles=[], history=[])
            f.write_text(json.dumps(data))
            self.assertNotIn("plan", route())
            dashboard = ns["dashboard_data"]
            active = dashboard({"id":7, "active":True}, "aviator")
            self.assertEqual(active["rounds"], [["1", 2.5]])
            self.assertEqual(active["partner_url"], "https://r1wapac.com/v3/aggressive-casino?p=la44")
            self.assertEqual(active["signal"], 2.5)
            self.assertEqual(active["simulation"]["pending"]["stake"], 1000)
            self.assertIsNone(active["highs"]["best_all"])  # Older exporter
            winner = dict(observation_id=1, observed_at=row["observed_at"], actual=250,
                          target=150, stake=1000, net=500, balance=100500, elevated=False)
            data["reference_replay"].update(best_all=winner, history=[winner], settled=1, wins=1)
            f.write_text(json.dumps(data))
            best = dashboard({"id":7, "active":True}, "aviator")["highs"]["best_all"]
            self.assertEqual((best["round_id"], best["net"]), ("1", 500))
            locked = dashboard({"id":7, "active":False}, "aviator")
            self.assertEqual(locked["signal_outcome"], {"id": "1", "net": 500})
            self.assertIsNone(locked["signal"])
            self.assertIsNone(locked["simulation"]["pending"])
            self.assertEqual(locked["simulation"]["history"], [])
            cycle_log = ns["aviator_cycle_log"]
            cycles = []
            for number in range(1, 10):
                ending = 0 if number in (1, 3, 5, 6, 8, 9) else 200000
                cycles.insert(0, dict(number=number, ending=ending, observed_at=now.isoformat()))
                losses = sum(c["ending"] == 0 for c in cycles)
                replay = dict(cycles=cycles, loss_cycles=losses)
                start = 9 if number == 9 else 5 if number >= 5 else 0
                expected = list(range(1, number-start+1))
                for snapshot in (replay, dict(replay, cycle_history_start=start)):
                    self.assertEqual([c["number"] for c in cycle_log(snapshot)], expected)
            data["observations"][0]["observed_at"]=(now-timedelta(seconds=121)).isoformat()
            f.write_text(json.dumps(data))
            self.assertEqual(route()["status"],"stale")
            self.assertNotIn("signal_outcome", dashboard({"id":7, "active":False}, "aviator"))
            self.assertIsNone(dashboard({"id":7, "active":True}, "aviator")["signal"])
            data["generated_at"]=(now-timedelta(seconds=16)).isoformat()
            f.write_text(json.dumps(data))
            self.assertEqual(route()["status"],"unavailable")

if __name__=="__main__":
    unittest.main()
