import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
def load(name, file):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod
observer = load("aviator_observer", "aviator_observer.py")
installer = load("installer", "stage-aviator-observer.py")

class ObserverTests(unittest.TestCase):
    def test_overlap(self):
        previous = tuple(range(100,130))
        self.assertEqual(observer.new_prefix(previous, previous), ())
        self.assertEqual(observer.new_prefix(previous, (777,)+previous[:-1]), (777,))
        self.assertEqual(observer.new_prefix(previous, (888,777)+previous[:-2]), (888,777))
        self.assertEqual(observer.new_prefix(previous, (100,)+previous[:-1]), (100,))
        self.assertIsNone(observer.new_prefix(previous, tuple(range(500,530))))
        self.assertEqual(observer.new_prefix(previous, previous[:-1]), ())
        self.assertEqual(observer.new_prefix(previous, (999,) + previous), (999,))
        self.assertEqual(observer.new_prefix(previous, previous + (999,)), ())
        self.assertEqual(observer.new_prefix(previous, (999,) + previous[:-3]), (999,))
        self.assertIsNone(observer.new_prefix(previous, previous[:11]))
        self.assertIsNone(observer.new_prefix((100,)*30, (200,)+(100,)*29))
    def test_values(self):
        self.assertEqual(observer.parse_values(["1.03x"]*13), (103,)*13)
        self.assertIsNone(observer.parse_values(["not a multiplier"]*13))
        self.assertIsNone(observer.parse_values(["0.90x"]*13))
    def test_patch_anchors(self):
        source = installer.NAV + "\n" + installer.INIT + installer.LOOP
        patched = installer.patch(source)
        self.assertIn("aviator_observer.poll(browser)", patched)
        self.assertIn("for attempt in range(3):", patched)
        self.assertIn("BROWSER NAVIGATION RETRY:", patched)
        with self.assertRaises(ValueError):
            installer.patch(installer.INIT + installer.LOOP)
        with self.assertRaises(ValueError):
            installer.patch(patched)

if __name__ == "__main__":
    unittest.main()
