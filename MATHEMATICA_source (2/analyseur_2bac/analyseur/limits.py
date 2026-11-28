"""C. Limites (aux bornes, en ±∞, aux points exclus et de raccordement)."""
import sympy as sp
from sympy import oo
from .parser import x
from .core import Step, Section, tx, ut, Func, fnum, sorted_unique

USUELLES = (r" Limites usuelles : $\lim_{x\to+\infty}\frac{\ln x}{x}=0$, $\lim_{x\to+\infty}\frac{e^x}{x^n}=+\infty$, "
            r"$\lim_{x\to 0^+}x\ln x=0$, $\lim_{x\to-\infty}x^ne^x=0$.")


def limit_points(f: Func):
    """Couples (a, côté) à étudier."""
    pts = []
    for I in f.comps:
        pts.append((I.start, "+"))
        pts.append((I.end, "-"))
    ends = {I.start for I in f.comps} | {I.end for I in f.comps}
    for b in f.breaks:
        if b not in ends:
            pts += [(b, "-"), (b, "+")]
    seen, out = set(), []
    for a, s in pts:
        key = (a, s if a.is_finite else "")
        if key not in seen:
            seen.add(key); out.append((a, s))
    return out


def _l(e, a, side):
    try:
        L = sp.limit(e, x, a, side)
        if L.has(sp.AccumBounds, sp.Limit):
            return None
        return L
    except Exception:
        return None


def describe(expr, a, side):
    """Règle + lignes de calcul adaptées à la forme de l'expression."""
    arrow = rf"x\to {tx(a)}" + ("" if not a.is_finite else f"^{{{side}}}")
    num, den = sp.fraction(sp.together(expr))
    calc, rule = [], ""
    if den != 1 and den.has(x):
        ln, ld = _l(num, a, side), _l(den, a, side)
        calc += [rf"\lim_{{{arrow}}} \left({tx(num)}\right) = {tx(ln) if ln is not None else '?'}",
                 rf"\lim_{{{arrow}}} \left({tx(den)}\right) = {tx(ld) if ld is not None else '?'}"]
        if ln is None or ld is None:
            rule = "Quotient de deux limites."
        elif ld == 0 and ln == 0:
            rule = ("Forme indéterminée $\\frac{0}{0}$ : on factorise numérateur et dénominateur pour simplifier, "
                    "ou on multiplie par l'expression conjuguée s'il y a des racines.")
        elif ld == 0:
            rule = ("Le numérateur tend vers un nombre non nul et le dénominateur vers $0$ : la limite est $\\pm\\infty$, "
                    "le signe se trouve avec le signe du dénominateur (règle des signes).")
        elif ln in (oo, -oo) and ld in (oo, -oo):
            rule = ("Forme indéterminée $\\frac{\\infty}{\\infty}$ : on factorise par le terme de plus haut degré "
                    "(ou croissances comparées)." + (USUELLES if expr.has(sp.exp, sp.log) else ""))
        else:
            rule = "Opérations sur les limites (quotient)."
        return rule, calc
    terms = sp.Add.make_args(sp.expand(expr)) if expr.is_Add else [expr]
    if len(terms) > 1:
        ls = [_l(t, a, side) for t in terms]
        calc += [rf"\lim_{{{arrow}}} \left({tx(t)}\right) = {tx(L) if L is not None else '?'}" for t, L in zip(terms, ls)]
        if oo in ls and -oo in ls:
            rule = "Forme indéterminée $+\\infty-\\infty$ : on factorise par le terme dominant"
            rule += " ou on multiplie par l'expression conjuguée (racines)." if expr.has(sp.sqrt) or expr.has(sp.Pow) and any(
                isinstance(q, sp.Pow) and q.exp.is_Rational and not q.exp.is_Integer for q in sp.preorder_traversal(expr)) else "."
            if expr.has(sp.exp, sp.log):
                rule += USUELLES
        else:
            rule = "Limite d'une somme : somme des limites."
        return rule, calc
    if a.is_finite and not (_l(expr, a, side) in (oo, -oo)):
        rule = "$f$ est continue en $a$ (opérations usuelles) : la limite est obtenue par substitution."
    else:
        rule = "Limites usuelles et opérations sur les limites." + (USUELLES if expr.has(sp.exp, sp.log) else "")
    return rule, calc


def study(f: Func) -> Section:
    sec = Section("limites", "3. Limites")
    sec.data["limits"] = {}
    for a, side in limit_points(f):
        p = f.side_piece(a, side if a.is_finite else ("-" if a == oo else "+"))
        L = f.limit(a, side)
        if a.is_finite:
            title = rf"Limite en ${tx(a)}$ à {'droite' if side == '+' else 'gauche'}"
            sym = rf"\lim_{{x\to {tx(a)}^{{{side}}}}} f(x)"
        else:
            title = f"Limite en ${tx(a)}$"
            sym = rf"\lim_{{x\to {tx(a)}}} f(x)"
        if p is None:
            continue
        rule, calc = describe(p.expr, a, side)
        calc = [rf"f(x) = {tx(p.expr)}"] + calc
        if L is None:
            sec.steps.append(Step(title=title, rule=rule, calc=calc,
                                  result=f"La limite $ {sym} $ **n'a pas pu être déterminée** (elle n'existe peut-être pas, "
                                         "par exemple si $f$ oscille).",
                                  explain="Le programme ne donne jamais un résultat qu'il ne peut pas justifier.",
                                  status="non déterminé"))
            sec.data["limits"][(a, side)] = None
            continue
        ok = f.check_limit(a, side, L)
        calc.append(rf"{sym} = {tx(L)}")
        expl = {oo: "La courbe monte indéfiniment (ou s'éloigne vers le haut).", -oo: "La courbe descend indéfiniment."}.get(
            L, "Les valeurs de $f(x)$ se rapprochent de ce nombre.")
        sec.steps.append(Step(title=title, rule=rule, calc=calc, result=f"$ {sym} = {tx(L)} $", explain=expl,
                              status="vérifié numériquement" if ok else "à contrôler (le contrôle numérique n'est pas concluant)"))
        sec.data["limits"][(a, side)] = L
    return sec
