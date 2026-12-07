import ast
import json
import tempfile
import unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path

# Exercise the actual route body without loading unrelated Telegram configuration.
class App:
    def get(self,*args,**kwargs):
        return lambda f:f

class HistoryTest(unittest.TestCase):
    def test_route(self):
        source=Path(__file__).resolve().parents[1]/"main.py"
        node=next(n for n in ast.parse(source.read_text()).body if isinstance(n,ast.FunctionDef) and n.name=="aviator_history")
        node.decorator_list=[]
        # Response wrapper is provided by the installed FastAPI dependency in deployment.
        for stmt in list(node.body):
            if isinstance(stmt,ast.ImportFrom) and stmt.module=="fastapi.responses":
                node.body.remove(stmt)
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/"latest.json"
            ns={"Path":lambda _:f,"json":json,"JSONResponse":lambda data,headers:data}
            exec(compile(ast.Module(body=[node],type_ignores=[]),str(source),"exec"),ns)
            route=ns["aviator_history"]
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
            data["observations"][0]["observed_at"]=(now-timedelta(seconds=121)).isoformat()
            f.write_text(json.dumps(data))
            self.assertEqual(route()["status"],"stale")
            data["generated_at"]=(now-timedelta(seconds=16)).isoformat()
            f.write_text(json.dumps(data))
            self.assertEqual(route()["status"],"unavailable")

if __name__=="__main__":
    unittest.main()
