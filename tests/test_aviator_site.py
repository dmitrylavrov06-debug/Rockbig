"""Aviator route, separate history, and fail-closed data handling."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class AviatorSiteTest(unittest.TestCase):
    def test_aviator(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            output = root / "public"
            snapshot = root / "aviator.json"
            env = dict(os.environ, GOLDENKEF_AVIATOR_DATA=str(snapshot),
                       GOLDENKEF_TEXT_DB=str(root / "missing.db"))

            def build():
                subprocess.run([sys.executable, str(ROOT / "scripts/build-public-site.py"),
                                str(output)], env=env, check=True)
                return (output / "aviator/index.html").read_text(encoding="utf-8")

            env["GOLDENKEF_AVIATOR_MODE"] = "demo"
            demo = build()
            self.assertIn("AVIATOR · ДЕМО", demo)
            self.assertIn("Синтетические тестовые числа", demo)
            for tab in ("live", "sim", "records", "events", "profile"):
                self.assertIn('id="'+tab+'Tab"', demo)
            self.assertIn("demoDashboard", demo)
            self.assertIn('id="aviatorHistoryPanel"', demo)
            self.assertIn("refreshAviatorHistory", demo)
            self.assertLess(demo.index('id="avOverview"'), demo.index('id="avGraph"'))
            self.assertLess(demo.index('id="avGraph"'), demo.index('id="avHistory"'))
            self.assertLess(demo.index('id="avHistory"'), demo.index('id="avStats"'))
            self.assertIn("pane.hidden=pane.dataset.avView!==view", demo)
            self.assertIn("function avReplay(rows)", demo)
            self.assertIn("function avHistoricalModel(rows)", demo)
            self.assertIn('id="avModelCard"', demo)
            self.assertIn("renderAvHistoricalModel(rows)", demo)
            self.assertIn("Не сигнал на будущий раунд", demo)
            self.assertIn("byId('avProfile').append(byId('profile'))", demo)
            for view in ("overview", "balance", "records", "events", "profile"):
                self.assertIn('data-av-view="'+view+'"', demo)
                self.assertIn('data-av-tab="'+view+'"', demo)
            for element in ("avAverage10", "avAverageAll", "avAverage100", "avOverviewSample", "avMedian", "avHistoryArtSlot", "avHistoryStatus", "avHistoryBands"):
                self.assertIn('id="'+element+'"', demo)
            for size in ("20", "50", "100"):
                self.assertIn('data-av-range="'+size+'"', demo)
            self.assertIn("avHistoryArtSlot').append(byId('aviatorArt').parentElement)", demo)
            self.assertIn("if(aviatorHistory){await refreshAviatorHistory();return}", demo)
            self.assertIn("/api/site/aviator-history", demo)
            self.assertIn("Последний наблюдавшийся коэффициент, не сигнал", demo)
            self.assertIn("GOLDEN KEF · Aviator · История", demo)
            self.assertIn("aviatorArt", demo)
            for element in ("avAircraft", "avPropeller", "avTrail", "avLaunchPlane"):
                self.assertIn('id="'+element+'"', demo)
            self.assertIn("body.aviator.quietMotion::before", demo)
            self.assertIn("@media(prefers-reduced-motion:reduce)", demo)
            self.assertIn("Синтетические тестовые числа", demo)
            env["GOLDENKEF_AVIATOR_MODE"] = "real"
            self.assertIn("Данные Aviator пока недоступны", build())
            self.assertIn('href="/aviator/"', (output / "index.html").read_text())
            self.assertIn("?game=aviator", (output / "app/index.html").read_text())
            self.assertIn("https://goldenkef.xyz/aviator/", (output / "sitemap.xml").read_text())
            data = {"game": "aviator", "updated_at": datetime.now(timezone.utc).isoformat(),
                    "rounds": [[str(i), i+1] for i in range(100)]}
            snapshot.write_text(json.dumps(data))
            doc = build()
            self.assertIn("5.50×", doc)
            self.assertIn("50.50×", doc)
            self.assertIn("Снимок данных на момент сборки", doc)
            data["game"] = "luckyjet"
            snapshot.write_text(json.dumps(data))
            self.assertIn("Данные Aviator пока недоступны", build())
            data["game"] = "aviator"
            data["updated_at"] = (datetime.now(timezone.utc)-timedelta(hours=1)).isoformat()
            snapshot.write_text(json.dumps(data))
            self.assertIn("Данные устарели", build())

if __name__ == "__main__":
    unittest.main()
