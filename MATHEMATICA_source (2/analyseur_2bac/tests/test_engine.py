"""Tests mathématiques de base. Lancer :  python -m unittest discover -s tests -v   (ou pytest)."""
import sys, os, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sympy as sp
from sympy import oo, Interval, FiniteSet
from analyseur.parser import x, parse_function as P, parse_interval, parse_condition, MathInputError
from analyseur.core import Func, Unsupported, fmt_set
from analyseur.analyzer import Params, analyze
from analyseur import inverse, variations, continuity, derivatives, tangent, asymptotes


def F(s, **k):
    return Func.build(P(s), **k)


class Parser(unittest.TestCase):
    def test_syntax(self):
        self.assertEqual(P("x^2-3x+1"), x**2 - 3*x + 1)
        self.assertEqual(P("|x-1|"), sp.Abs(x - 1))
        self.assertEqual(P("xe^x"), x*sp.exp(x))
        self.assertEqual(P("ln(x)"), sp.log(x))

    def test_rejects(self):
        for bad in ("foo(x)", "x+y", "", "|x"):
            with self.assertRaises(MathInputError):
                P(bad)

    def test_interval(self):
        self.assertEqual(parse_interval("]1 ; +oo["), Interval.open(1, oo))


class Domain(unittest.TestCase):
    def test_rational(self):
        self.assertEqual(F("(x+1)/(x-2)").domain, sp.Union(Interval.open(-oo, 2), Interval.open(2, oo)))

    def test_sqrt_log(self):
        self.assertEqual(F("sqrt(x^2-1)").domain, sp.Union(Interval(-oo, -1), Interval(1, oo)))
        self.assertEqual(F("ln(x-3)").domain, Interval.open(3, oo))

    def test_abs_split(self):
        f = F("|x-1|")
        self.assertEqual(len(f.pieces), 2)
        self.assertEqual(f.val(-2), 3)

    def test_trig_needs_interval(self):
        with self.assertRaises(Unsupported):
            F("tan(x)")
        f = F("tan(x)", restrict=Interval(0, sp.pi))
        self.assertFalse(f.contains(sp.pi/2))


class Limits(unittest.TestCase):
    def test_values(self):
        f = F("(x^2-1)/(x-1)")
        self.assertEqual(f.limit(1, "+"), 2)
        self.assertEqual(f.limit(oo), oo)
        g = F("1/x")
        self.assertEqual(g.limit(0, "+"), oo)
        self.assertEqual(g.limit(0, "-"), -oo)
        self.assertEqual(F("ln(x)/x").limit(oo), 0)
        self.assertEqual(F("sqrt(x^2+1)-x").limit(oo), 0)

    def test_nonexistent_not_invented(self):
        self.assertIsNone(F("sin(x)").limit(oo))


class Derivatives(unittest.TestCase):
    def test_symbolic_vs_numeric(self):
        for s in ("x^3-3x+1", "ln(x)/x", "x*exp(-x)", "sqrt(x^2+1)", "(x^2+1)/(x-1)"):
            f = F(s); d = f.deriv()
            self.assertTrue(derivatives.verify_derivative(f, d), s)

    def test_second(self):
        f = F("x^3"); self.assertEqual(sp.simplify(f.deriv().deriv().pieces[0].expr - 6*x), 0)

    def test_half_tangent_sqrt(self):
        f = F("sqrt(x)"); d = f.deriv()
        sec = continuity.derivability(f, d, [0])
        self.assertEqual(sec.data["deriv"][sp.Integer(0)]["kind"], "demi-tangente verticale")

    def test_corner(self):
        f = F("|x|"); d = f.deriv()
        sec = continuity.derivability(f, d, [0])
        self.assertEqual(sec.data["deriv"][sp.Integer(0)]["kind"], "point anguleux")


class Continuity(unittest.TestCase):
    def test_piecewise(self):
        spec = [(P("x^2"), Interval.open(-oo, 1), ""), (P("2x-1"), Interval(1, oo), "")]
        f = Func.build(spec)
        sec = continuity.continuity(f, [1])
        self.assertEqual(sec.data["continuity"][sp.Integer(1)], "continue")
        d = f.deriv()
        dv = continuity.derivability(f, d, [1])
        self.assertEqual(dv.data["deriv"][sp.Integer(1)]["kind"], "dérivable")   # pentes 2 et 2

    def test_jump(self):
        spec = [(P("x"), Interval.open(-oo, 0), ""), (P("x+1"), Interval(0, oo), "")]
        sec = continuity.continuity(Func.build(spec), [0])
        self.assertEqual(sec.data["continuity"][sp.Integer(0)], "discontinue")


class Variations(unittest.TestCase):
    def test_cubic_extrema(self):
        f = F("x^3-3x"); sec = variations.variations(f, f.deriv())
        ext = {(k, a): v for k, a, v in sec.data["extrema"]}
        self.assertEqual(ext[("max", -1)], 2)
        self.assertEqual(ext[("min", 1)], -2)

    def test_inflection(self):
        f = F("x^3-3x"); d = f.deriv()
        _, infl = variations.concavity(f, d, d.deriv())
        self.assertEqual([(a, v) for a, v, _ in infl.data["inflexions"]], [(0, 0)])

    def test_abs_min(self):
        f = F("|x-1|"); sec = variations.variations(f, f.deriv())
        self.assertIn(("min", 1, 0), [(k, a, v) for k, a, v in sec.data["extrema"]])


class Asymptotes(unittest.TestCase):
    def test_oblique_vertical(self):
        a = asymptotes.study(F("(x^2+1)/(x-1)")).data["asym"]
        types = [i["type"] for i in a]
        self.assertIn("V", types)
        ob = [i for i in a if i["type"] == "O"][0]
        self.assertEqual((ob["m"], ob["p"]), (1, 1))

    def test_horizontal(self):
        a = asymptotes.study(F("(2x+1)/(x-1)")).data["asym"]
        self.assertTrue(any(i["type"] == "H" and i["y"] == 2 for i in a))


class Tangent(unittest.TestCase):
    def test_equation(self):
        f = F("x^2"); d = f.deriv()
        t = tangent.study(f, d, d.deriv(), 2).data["tangent"]
        self.assertEqual((t["m"], t["p"]), (4, -4))


class Inverse(unittest.TestCase):
    def test_exact_inverse(self):
        f = F("x^2-2x"); sec = inverse.study(f, f.deriv(), parse_interval("]-oo ; 1]"))
        inv = sec.data["inverse"]
        self.assertEqual(inv["J"], Interval(-1, oo))
        self.assertEqual(sp.simplify(inv["expr"] - (1 - sp.sqrt(sp.Symbol("y", real=True) + 1))), 0)

    def test_refuses_false_inverse(self):
        f = F("x^2"); sec = inverse.study(f, f.deriv(), parse_interval("[-1 ; 1]"))
        self.assertNotIn("inverse", sec.data)
        self.assertIn("pas", sec.steps[-1].result)

    def test_inverse_derivative(self):
        f = F("x^3+x"); sec = inverse.study(f, f.deriv(), None, sp.Integer(2))
        txt = " ".join(s.result for s in sec.steps)
        self.assertIn("\\frac{1}{4}", txt)   # f(1)=2, f'(1)=4


class Equations(unittest.TestCase):
    def test_solutions_verified(self):
        res = analyze(Params(expr="x^3-3x", ks="2"))
        sec = [s for s in res.sections if s.key == "equations"][0]
        sols = sec.data["solutions"]
        self.assertEqual(sorted(sols["Équation $f(x)=2$"]), [-1, 2])


class FullPipeline(unittest.TestCase):
    CASES = ["x^3-3x+1", "(x^2+1)/(x-1)", "sqrt(x^2-1)", "ln(x)/x", "x*exp(-x)", "|x^2-1|", "exp(x)/(x-1)"]

    def test_all_sections_present(self):
        for s in self.CASES:
            res = analyze(Params(expr=s))
            self.assertEqual(len(res.sections), 16, s)
            for sec in res.sections:
                self.assertTrue(sec.steps, (s, sec.title))

    def test_piecewise_pipeline(self):
        res = analyze(Params(pieces=[("x^2", "x<1"), ("2x-1", "x>=1")]))
        self.assertEqual(len(res.sections), 16)

    def test_trig_pipeline(self):
        res = analyze(Params(expr="sin(x)+cos(x)", restrict="[0 ; 2*pi]"))
        self.assertEqual(len(res.sections), 16)

    def test_pdf(self):
        from analyseur.report import build_pdf
        pdf = build_pdf(analyze(Params(expr="x^2-4x+3")), None, "test")
        self.assertTrue(pdf.startswith(b"%PDF"))


if __name__ == "__main__":
    unittest.main()
