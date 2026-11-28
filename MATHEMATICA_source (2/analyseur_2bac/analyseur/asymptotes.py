"""G. Branches infinies et asymptotes, position de la courbe par rapport à elles."""
import sympy as sp
import mpmath as mp
from sympy import oo, S
from .parser import x
from .core import Step, Section, tx, ut, Func, fnum, scan, clean, fmt_set
from .limits import limit_points
from .tables import TableData


def _far_sign(expr, inf):
    """Signe de expr au voisinage de ±oo (évaluation haute précision en trois points lointains)."""
    mp.mp.dps = 80
    g = sp.lambdify(x, expr, "mpmath")
    sgn = 1 if inf == oo else -1
    signs = set()
    for k in (6, 9, 12):
        try:
            v = mp.re(g(sgn * mp.mpf(10) ** k))
        except Exception:
            return None
        signs.add(0 if v == 0 else (1 if v > 0 else -1))
    return signs.pop() if len(signs) == 1 else None


def _position_infinity(f, p, line_expr, inf):
    h = clean(p.expr - line_expr)
    s = _far_sign(h, inf)
    where = "+\\infty" if inf == oo else "-\\infty"
    if s is None or s == 0:
        return f"Position au voisinage de ${where}$ non déterminée automatiquement.", None
    txt = "$C_f$ est **au-dessus** de l'asymptote" if s > 0 else "$C_f$ est **en dessous** de l'asymptote"
    return f"{txt} au voisinage de ${where}$ (signe de $f(x)-({tx(line_expr)})$ : {'+' if s > 0 else '−'}).", s


def study(f: Func) -> Section:
    sec = Section("asymptotes", "7. Branches infinies")
    asym = []
    # --- verticales
    verticals = {}
    for a, side in limit_points(f):
        if a.is_finite:
            L = f.limit(a, side)
            if L in (oo, -oo):
                verticals.setdefault(a, []).append((side, L))
    for a, lst in verticals.items():
        calc = [rf"\lim_{{x\to {tx(a)}^{{{s}}}}} f(x) = {tx(L)}" for s, L in lst]
        pos = " ; ".join(
            f"à {'droite' if s == '+' else 'gauche'} de ${tx(a)}$ la courbe {'monte vers' if L == oo else 'descend vers'} ${tx(L)}$"
            for s, L in lst)
        sec.steps.append(Step(
            title=f"Asymptote verticale en $x={tx(a)}$",
            rule="Si $\\lim_{x\\to a^{\\pm}} f(x)=\\pm\\infty$, la droite $x=a$ est asymptote verticale à $C_f$.",
            calc=calc, result=f"La droite $x={tx(a)}$ est **asymptote verticale**. Position : {pos}.",
            explain="La courbe se colle à une droite verticale sans jamais la traverser.", status="vérifié numériquement"))
        asym.append(dict(type="V", x=a))
    # --- aux infinis
    for inf in (-oo, oo):
        if not any((I.end == inf or I.start == inf) for I in f.comps):
            continue
        side = "-" if inf == oo else "+"
        p = f.side_piece(inf, side)
        L = f.limit(inf)
        nm = tx(inf)
        if L is None:
            sec.steps.append(Step(title=f"Branche infinie en ${nm}$", result="La limite en ce point n'est pas déterminée : on ne conclut pas.",
                                  status="non déterminé"))
            continue
        if L.is_finite:
            txt, s = _position_infinity(f, p, L, inf)
            sec.steps.append(Step(
                title=f"Asymptote horizontale en ${nm}$",
                rule="Si $\\lim_{x\\to\\pm\\infty}f(x)=\\ell$ (fini), la droite $y=\\ell$ est asymptote horizontale à $C_f$. "
                     "Position : on étudie le signe de $f(x)-\\ell$.",
                calc=[rf"\lim_{{x\to {nm}}} f(x) = {tx(L)}", rf"f(x) - {tx(L)} = {tx(clean(p.expr - L))}"],
                result=f"La droite $y={tx(L)}$ est **asymptote horizontale** en ${nm}$. " + txt,
                explain="À l'infini, la courbe se rapproche d'une droite horizontale.", status="vérifié numériquement"))
            asym.append(dict(type="H", y=L, at=inf))
            continue
        a_ = None
        try:
            a_ = sp.limit(p.expr / x, x, inf)
            if a_.has(sp.AccumBounds, sp.Limit):
                a_ = None
        except Exception:
            pass
        calc = [rf"\lim_{{x\to {nm}}} f(x) = {tx(L)}", rf"\lim_{{x\to {nm}}} \frac{{f(x)}}{{x}} = {tx(a_) if a_ is not None else '?'}"]
        if a_ is None:
            sec.steps.append(Step(title=f"Branche infinie en ${nm}$", calc=calc, result="Le calcul de $\\lim f(x)/x$ n'a pas abouti : on ne conclut pas.", status="non déterminé"))
        elif a_ == 0:
            sec.steps.append(Step(
                title=f"Branche infinie en ${nm}$", rule="Si $f(x)\\to\\pm\\infty$ et $\\frac{f(x)}{x}\\to 0$ : branche parabolique de direction l'axe $(Ox)$.",
                calc=calc, result="**Branche parabolique de direction $(Ox)$**.", explain="La courbe s'éloigne à l'infini en s'aplatissant par rapport à une droite : pas d'asymptote."))
            asym.append(dict(type="PX", at=inf))
        elif a_ in (oo, -oo):
            sec.steps.append(Step(
                title=f"Branche infinie en ${nm}$", rule="Si $f(x)\\to\\pm\\infty$ et $\\left|\\frac{f(x)}{x}\\right|\\to+\\infty$ : branche parabolique de direction $(Oy)$.",
                calc=calc, result="**Branche parabolique de direction $(Oy)$**.", explain="La courbe monte (ou descend) plus vite que n'importe quelle droite."))
            asym.append(dict(type="PY", at=inf))
        else:
            try:
                b_ = sp.limit(clean(p.expr - a_ * x), x, inf)
                if b_.has(sp.AccumBounds, sp.Limit):
                    b_ = None
            except Exception:
                b_ = None
            calc.append(rf"\lim_{{x\to {nm}}} \left(f(x) - {tx(a_)}x\right) = {tx(b_) if b_ is not None else '?'}")
            if b_ is None:
                sec.steps.append(Step(title=f"Branche infinie en ${nm}$", calc=calc, result="Le calcul de $\\lim (f(x)-ax)$ n'a pas abouti : on ne conclut pas.", status="non déterminé"))
            elif b_.is_finite:
                line = a_ * x + b_
                txt, s = _position_infinity(f, p, line, inf)
                sec.steps.append(Step(
                    title=f"Asymptote oblique en ${nm}$",
                    rule="Si $\\lim\\frac{f(x)}{x}=a\\neq0$ (fini) et $\\lim\\,(f(x)-ax)=b$ (fini), la droite $y=ax+b$ est asymptote oblique.",
                    calc=calc, result=f"La droite $y={tx(sp.expand(line))}$ est **asymptote oblique** en ${nm}$. " + txt,
                    explain="À l'infini, la courbe se rapproche d'une droite inclinée.", status="vérifié numériquement"))
                asym.append(dict(type="O", m=a_, p=b_, at=inf))
            else:
                sec.steps.append(Step(
                    title=f"Branche infinie en ${nm}$",
                    rule="Si $\\frac{f(x)}{x}\\to a\\neq0$ mais $f(x)-ax\\to\\pm\\infty$ : branche parabolique de direction la droite $y=ax$.",
                    calc=calc, result=f"**Branche parabolique de direction la droite $y={tx(a_)}x$**.", explain="Pas d'asymptote : la courbe s'écarte de la droite."))
                asym.append(dict(type="PO", m=a_, at=inf))
    if not sec.steps:
        sec.steps.append(Step(title="Branches infinies", result="Le domaine est borné et aucune limite infinie : pas de branche infinie.",
                              explain="Il n'y a ni asymptote ni branche infinie."))
    sec.data["asym"] = asym
    return sec
