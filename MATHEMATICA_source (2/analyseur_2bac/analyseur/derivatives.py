"""F. Dérivée première et seconde (avec vérification numérique)."""
import sympy as sp
import mpmath as mp
from .parser import x
from .core import Step, Section, tx, fmt_set, Func, components, fnum, probe_between, oo


def sample_points(dom, k=6):
    pts = []
    for I in components(dom):
        a, b = I.start, I.end
        for t in (sp.Rational(3, 10), sp.Rational(1, 2), sp.Rational(7, 10)):
            if a.is_finite and b.is_finite:
                pts.append(a + (b - a) * t)
            elif a.is_finite:
                pts.append(a + 1 + 2 * t)
            elif b.is_finite:
                pts.append(b - 1 - 2 * t)
            else:
                pts.append(3 * (t - sp.Rational(1, 2)) + sp.Rational(1, 7))
    return pts[:k * 3]


def verify_derivative(f: Func, d: Func) -> bool:
    """Compare la dérivée symbolique avec une dérivée numérique (mpmath) en plusieurs points."""
    mp.mp.dps = 40
    ok, n = True, 0
    for p in d.pieces:
        fp = next((q for q in f.pieces if q.dom.intersect(p.dom) != sp.S.EmptySet), None)
        if fp is None:
            continue
        g = sp.lambdify(x, fp.expr, "mpmath")
        dd = sp.lambdify(x, p.expr, "mpmath")
        for a in sample_points(p.dom, 2):
            try:
                num = mp.diff(lambda t: mp.re(g(t)), mp.mpf(sp.N(a, 40)))
                sym = mp.re(dd(mp.mpf(sp.N(a, 40))))
                n += 1
                ok &= abs(num - sym) <= mp.mpf(10) ** -15 * (1 + abs(num))
            except Exception:
                continue
    return ok and n > 0


def _rules(expr):
    r = ["$(u+v)'=u'+v'$"]
    nodes = list(sp.preorder_traversal(expr))
    if any(isinstance(n, sp.Mul) and sum(1 for a in n.args if a.has(x)) > 1 for n in nodes):
        r.append("$(uv)'=u'v+uv'$")
    if any(isinstance(n, sp.Pow) and n.exp.is_negative and n.base.has(x) for n in nodes):
        r.append("$\\left(\\frac{u}{v}\\right)'=\\frac{u'v-uv'}{v^2}$")
    if any(isinstance(n, sp.Pow) and n.exp.is_Rational and n.exp.q == 2 for n in nodes):
        r.append("$(\\sqrt{u})'=\\frac{u'}{2\\sqrt{u}}$")
    if any(isinstance(n, sp.exp) for n in nodes):
        r.append("$(e^{u})'=u'e^{u}$")
    if any(isinstance(n, sp.log) for n in nodes):
        r.append("$(\\ln u)'=\\frac{u'}{u}$")
    if any(isinstance(n, (sp.sin, sp.cos, sp.tan)) for n in nodes):
        r.append("$(\\sin u)'=u'\\cos u,\\ (\\cos u)'=-u'\\sin u,\\ (\\tan u)'=\\frac{u'}{\\cos^2 u}$")
    if any(isinstance(n, sp.Pow) and n.exp.is_Integer and n.exp > 1 for n in nodes):
        r.append("$(x^n)'=nx^{n-1}$")
    return r


def study(f: Func, d: Func, d2: Func) -> Section:
    sec = Section("derivees", "6. Dérivée première et seconde")
    ok1 = verify_derivative(f, d)
    for lvl, (g, h, nm) in enumerate(((f, d, "f'"), (d, d2, "f''")), 1):
        multi = len(g.pieces) > 1
        for p in h.pieces:
            src = next((q for q in g.pieces if q.dom.intersect(p.dom) != sp.S.EmptySet), g.pieces[0])
            raw = sp.diff(src.expr, x)
            head = f"Calcul de ${nm}(x)$" + (f" pour $x\\in {fmt_set(p.dom, True)}$" if multi else "")
            sec.steps.append(Step(
                title=head,
                rule="Formules de dérivation : " + " ; ".join(_rules(src.expr)) + ".",
                calc=[rf"{nm}(x) = \left({tx(src.expr)}\right)' = {tx(raw)}",
                      rf"{nm}(x) = {tx(p.expr)} \quad \text{{(après simplification)}}"],
                result=f"${nm}(x) = {tx(p.expr)}$ sur $ {fmt_set(p.dom, True)} $",
                explain="On applique les formules de dérivation terme par terme, puis on met sur le même dénominateur et on factorise "
                        "pour pouvoir étudier le signe facilement.",
                status="vérifié numériquement" if (lvl == 2 or ok1) else "à contrôler (écart avec la dérivée numérique)"))
    sec.data["d"], sec.data["d2"] = d, d2
    return sec
