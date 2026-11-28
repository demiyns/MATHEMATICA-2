"""A. Domaine de définition."""
import sympy as sp
from sympy import S
from sympy.solvers.inequalities import solve_univariate_inequality
from .parser import x
from .core import Step, Section, fmt_set, tx, Func


def restrictions(expr):
    """Liste (type, sous-expression) des conditions d'existence de expr."""
    out = []
    for n in sp.preorder_traversal(expr):
        if isinstance(n, sp.Pow) and n.args[0].has(x):
            b, e = n.args
            if e.has(x):
                out.append(("pos", b))
            elif e.is_Rational and e.q % 2 == 0:
                out.append(("pos" if e < 0 else "nonneg", b))
            elif e.is_Rational and e < 0:
                out.append(("nonzero", b))
            elif not e.is_Rational and e.is_number:
                out.append(("pos", b))
        elif isinstance(n, sp.log):
            out.append(("pos", n.args[0]))
        elif isinstance(n, sp.tan):
            out.append(("nonzero", sp.cos(n.args[0])))
        elif isinstance(n, sp.cot):
            out.append(("nonzero", sp.sin(n.args[0])))
        elif isinstance(n, (sp.asin, sp.acos)):
            out.append(("range", n.args[0]))
    seen, uniq = [], []
    for k, b in out:
        if (k, b) not in seen:
            seen.append((k, b)); uniq.append((k, b))
    return uniq


def _solve(kind, b, within):
    if kind == "nonzero":
        return within - sp.solveset(b, x, within)
    if kind == "range":
        return solve_univariate_inequality((b >= -1) & (b <= 1), x, relational=False, domain=within)
    rel = b > 0 if kind == "pos" else b >= 0
    return solve_univariate_inequality(rel, x, relational=False, domain=within)


_TXT = {"nonzero": (r"\neq 0", "dénominateur (ou tan, cot) : il ne doit pas être nul"),
        "pos": ("> 0", "logarithme, puissance de base variable ou racine au dénominateur : l'expression doit être strictement positive"),
        "nonneg": (r"\geq 0", "racine carrée : l'expression sous la racine doit être positive ou nulle"),
        "range": (r"\in [-1,1]", "arcsin / arccos : l'argument doit être dans [-1 ; 1]")}


def study(f: Func, restrict=None) -> Section:
    sec = Section("domaine", "1. Domaine de définition")
    multi = len(f.pieces) > 1
    for k, p in enumerate(f.pieces, 1):
        res = restrictions(p.expr)
        calc, sets, ok = [], [], True
        for kind, b in res:
            try:
                st = _solve(kind, b, S.Reals)
                sets.append(st)
                sym, _ = _TXT[kind]
                calc.append(rf"{tx(b)} {sym} \iff x \in {fmt_set(st, tex=True)}")
            except Exception:
                ok = False
                calc.append(rf"{tx(b)} {_TXT[kind][0]} \quad (\text{{résolution non automatique}})")
        if not res:
            calc.append(r"\text{Aucune restriction : } x \in \mathbb{R}")
        calc_dom = p.dom
        check = ""
        if ok and res:
            inter = S.Reals
            for st in sets:
                inter = inter.intersect(st)
            if p.cond is not None:
                inter = inter.intersect(p.cond)
            same = (inter - calc_dom) == S.EmptySet and (calc_dom - inter) == S.EmptySet
            check = " Vérification croisée avec SymPy : ✓ identique." if same else \
                    " ⚠️ SymPy donne un résultat légèrement différent ; le résultat de SymPy est retenu."
        rules = "; ".join(sorted({_TXT[kd][1] for kd, _ in res})) or "Pas de dénominateur, racine ni logarithme."
        head = f"Morceau {k} : $f(x) = {tx(p.expr)}$" + (f" pour $x \\in {fmt_set(p.cond, True)}$" if multi and p.cond is not None else "")
        sec.steps.append(Step(
            title=head if multi else "Conditions d'existence",
            rule="$f(x)$ existe si toutes les opérations ont un sens dans $\\mathbb{R}$ : " + rules + ".",
            calc=calc + [rf"D = {fmt_set(calc_dom, True)}"],
            result=f"Domaine de ce morceau : $D = {fmt_set(calc_dom, True)}$." + check,
            explain="On cherche les valeurs de $x$ pour lesquelles on a le droit de calculer $f(x)$.",
            status="prouvé"))
    sec.steps.append(Step(
        title="Conclusion",
        calc=[rf"D_f = {fmt_set(f.domain, True)}"],
        result=f"$D_f = {fmt_set(f.domain, True)}$",
        explain="Ce sont toutes les valeurs de $x$ pour lesquelles $f(x)$ existe. "
                "On étudiera la fonction uniquement sur cet ensemble."))
    sec.data["Df"] = f.domain
    return sec
