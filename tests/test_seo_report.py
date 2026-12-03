import importlib.util
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("seo_report", Path(__file__).resolve().parents[1] / "scripts/seo-report.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class SeoReportTests(unittest.TestCase):
    def test_weighted_totals_and_escaping(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "Queries.csv"
            file.write_text("Top queries,Clicks,Impressions,CTR,Position\n<script>,2,10,20%,2\nexample,3,90,3.33%,6\n", encoding="utf-8")
            dimension, rows = mod.read_rows(file)
            html = mod.report(dimension, rows)
            self.assertIn("5.00%", html)
            self.assertIn("5.60", html)
            self.assertIn("&lt;script&gt;", html)
            self.assertNotIn("<script>", html)

    def test_duplicate_or_invalid(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "Pages.csv"
            for data in ("x,1,10,2\nx,2,10,3\n", "x,11,10,2\n"):
                file.write_text("Top pages,Clicks,Impressions,Position\n" + data, encoding="utf-8")
                with self.assertRaises(ValueError):
                    mod.read_rows(file)

    def test_empty(self):
        html = mod.report("Дата", [])
        self.assertIn("Строки: 0", html)
        self.assertIn("—", html)


if __name__ == "__main__":
    unittest.main()
