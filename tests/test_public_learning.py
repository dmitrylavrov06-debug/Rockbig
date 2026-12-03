import importlib.util
from pathlib import Path
import shutil
import subprocess
import unittest

spec = importlib.util.spec_from_file_location("learning", Path(__file__).resolve().parents[1] / "scripts/public_learning.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class LearningTests(unittest.TestCase):
    def test_localized_static_fallback(self):
        for lang in ("ru", "uk", "en"):
            for slug in mod.PAGES:
                html = mod.learning_content(slug, lang)
                self.assertIn('id="learning-lab"', html)
                self.assertIn("<noscript>", html)
                self.assertIn('data-controls hidden', html)
                self.assertIn('data-mean>5<', html)
                self.assertIn('data-median>2<', html)
                self.assertEqual(html.count("<meter "), 5)
                self.assertNotIn("https://", html)
        self.assertEqual(mod.learning_content("about", "ru"), "")

    @unittest.skipUnless(shutil.which("node"), "Node.js is required for arithmetic checks")
    def test_javascript_arithmetic(self):
        source = mod.JS + """
const assert = require('node:assert/strict');
const describe = module.exports;
assert.deepEqual(describe(18), {mean:5, median:2, counts:[2,2,0,1,0]});
assert.deepEqual(describe(98), {mean:21, median:2, counts:[2,2,0,0,1]});
assert.deepEqual(describe(1), {mean:1.6, median:1, counts:[3,2,0,0,0]});
for (let i = 1; i <= 100; i++) {
    const result = describe(i);
    assert.equal(result.counts.reduce((a,b) => a+b,0), 5);
}
for (const value of [0, 101, 1.5, NaN, Infinity]) assert.throws(() => describe(value));
"""
        subprocess.run(["node", "-"], input=source, text=True, check=True, capture_output=True)


if __name__ == "__main__":
    unittest.main()
