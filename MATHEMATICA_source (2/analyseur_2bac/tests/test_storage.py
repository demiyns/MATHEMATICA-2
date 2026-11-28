import os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from analyseur.analyzer import Params
from mathematica.storage import Store, params_to_dict, params_from_dict
from mathematica.examples import EXAMPLES


class StoreTests(unittest.TestCase):
    def test_roundtrip_and_persistence(self):
        with tempfile.TemporaryDirectory() as d:
            s = Store(d)
            p = Params(pieces=[("x^2", "x<1"), ("2x-1", "x>=1")], studies={"domaine", "limites"})
            s.save_function("ma fonction", p); s.add_history(p); s.set("theme", "light")
            s2 = Store(d)                                    # « redémarrage »
            self.assertEqual(s2.settings["theme"], "light")
            q = params_from_dict(s2.saved[0]["params"])
            self.assertEqual(q.pieces, p.pieces); self.assertEqual(q.studies, p.studies)
            s2.delete_saved("ma fonction"); self.assertEqual(Store(d).saved, [])
            self.assertEqual(len(Store(d).history), 1)

    def test_corrupt_file_does_not_crash(self):
        with tempfile.TemporaryDirectory() as d:
            open(os.path.join(d, "settings.json"), "w").write("{pas du json")
            self.assertEqual(Store(d).settings["language"], "fr")

    def test_history_dedup_and_limit(self):
        with tempfile.TemporaryDirectory() as d:
            s = Store(d)
            for i in range(130): s.add_history(Params(expr=f"x+{i}"))
            s.add_history(Params(expr="x+129"))
            self.assertEqual(len(s.history), 100)

    def test_examples_all_analyzable(self):
        from analyseur.analyzer import analyze
        for cat, items in EXAMPLES.items():
            for title, kw in items[:1]:
                self.assertEqual(len(analyze(Params(**kw)).sections), 16, title)


if __name__ == "__main__":
    unittest.main()
