"""L. Résolution d'équations — H. Position relative de deux courbes."""
import sympy as sp
from sympy import oo
from .parser import x
from .core import (ptval, Step, Section, tx, ut, fmt_set, approx, Func, scan, real_roots, clean, fnum, probe_between)
from .tables import TableData
from .variations import _same


def _sol_str(s):
    t = tx(s)
    return t if (s.is_Rational or s.is_Float) else f"{t} \\approx {approx(s)}"


def _solve(f: Func, g, title, eq_tex, kind):
    """Résout f(x)=g(x) sur Df ∩ Dg."""
    gf = g if isinstance(g, Func) else Func.build(sp.sympify(g))
    h = f.combine(gf, lambda u, v: u - v)
    calc, sols, exact = [], [], True
    for p in h.pieces:
        e = clean(p.expr)
        calc.append(rf"{eq_tex} \iff {tx(e)} = 0" + (rf" \quad (x \in {fmt_set(p.dom, True)})" if len(h.pieces) > 1 else ""))
        try:
            r, ex = real_roots(e, p.dom)
        except Exception:
            r, ex = [], True
        exact &= ex
        sols += r
        calc.append(rf"x \in \{{{', '.join(_sol_str(s) for s in r)}\}}" if r else r"\text{pas de solution dans ce morceau}")
    # vérification par substitution
    ok = True
    for s in sols:
        a, b = f.nval(s), gf.nval(s)
        ok &= a is not None and b is not None and abs(a - b) < 1e-8 * (1 + abs(a))
    res = ("**Solutions** : " + ", ".join(f"$x={_sol_str(s)}$" for s in sols)) if sols else "**Aucune solution** dans le domaine."
    if not exact:
        res += "  \n⚠️ Valeurs **approchées** (SymPy n'a pas pu résoudre exactement). Des solutions « tangentes » (sans changement de signe) ou en dehors de [-20 ; 20] peuvent être manquées."
    st = Step(title=title, rule=kind, calc=calc, result=res,
              explain="Résoudre $f(x)=g(x)$, c'est trouver les abscisses des points où les deux courbes se coupent.",
              status=("prouvé" if exact else "approché") + (" ; vérifié par substitution" if sols and ok else ""))
    return st, sols, h


def solve_section(f: Func, d: Func, ks, rhs_exprs, dom_note=True) -> Section:
    sec = Section("equations", "12. Résolution d'équations")
    sec.data["solutions"] = {}
    # f(x)=0
    todo = [("Équation $f(x)=0$", "f(x)=0", sp.Integer(0), "0")]
    for k in ks:
        todo.append((f"Équation $f(x)={tx(k)}$", f"f(x)={tx(k)}", k, "k"))
    todo.append(("Équation $f(x)=x$", "f(x)=x", x, "x"))
    for g, gl in rhs_exprs:
        todo.append((f"Équation $f(x)=g(x)$ avec $g(x)={tx(g)}$", "f(x)=g(x)", g, "g"))
    for title, eq, g, tag in todo:
        try:
            st, sols, h = _solve(f, g, title, eq, "On passe tout du même côté : $f(x)-g(x)=0$, on résout sur le domaine, puis on vérifie.")
        except Exception as ex:
            sec.steps.append(Step(title=title, result=f"Résolution impossible : {ex}", status="non déterminé"))
            continue
        sec.steps.append(st)
        sec.data["solutions"][title] = sols
        gtex = tx(g)
        interp = (f"Graphiquement : ce sont les abscisses des points d'intersection de $C_f$ et de la droite $y={gtex}$." if tag in ("0", "k") and True else
                  f"Graphiquement : ce sont les abscisses des points d'intersection de $C_f$ et de la courbe $y={gtex}$.")
        if tag == "0":
            interp = "Graphiquement : ce sont les abscisses des points d'intersection de $C_f$ avec l'axe des abscisses."
        if tag == "x":
            interp = "Graphiquement : ce sont les abscisses des points d'intersection de $C_f$ avec la droite $y=x$ (première bissectrice)."
        pts = ", ".join(f"$({tx(s)}\\ ;\\ {ptval(f, s)})$" for s in sols)
        sec.steps.append(Step(title="Interprétation graphique", result=interp + (f" Points d'intersection : {pts}." if sols else " Les courbes ne se coupent pas."),
                              explain="Une équation se « voit » sur le graphique : on repère où la courbe rencontre l'autre courbe."))
        if tag in ("0", "k") and not g.has(x):
            sec.steps += _count_steps(f, d, g, sols)
    return sec


def _count_steps(f, d, k, sols):
    """Nombre de solutions de f(x)=k par continuité et stricte monotonie."""
    keys, signs, marks, exact = scan(d, f)
    if not exact:
        return []
    lines, total = [], 0
    for i, s in enumerate(signs):
        if s not in ("+", "-"):
            continue
        a, b = keys[i], keys[i + 1]
        la, lb = f.limit(a, "+"), f.limit(b, "-")
        if la is None or lb is None:
            return []
        lo, hi = sorted([fnum(la), fnum(lb)])
        kv = fnum(k)
        if lo < kv < hi:
            total += 1
            lines.append(rf"\text{{sur }} \left]{tx(a)}, {tx(b)}\right[ : f \text{{ continue, strictement {'croissante' if s == '+' else 'décroissante'}, }} k={tx(k)} \in \left]{tx(min(la, lb, key=fnum))}, {tx(max(la, lb, key=fnum))}\right[ \Rightarrow 1 \text{{ solution}}")
    for kk in keys:
        if kk.is_finite and f.contains(kk) and f.val(kk) is not None and _same(f.val(kk), k):
            total += 1
            lines.append(rf"f({tx(kk)}) = {tx(k)} \Rightarrow x={tx(kk)} \text{{ est solution}}")
    consistent = total == len(sols)
    return [Step(title="Nombre de solutions (théorème de la bijection / des valeurs intermédiaires)",
                 rule="Si $f$ est continue et strictement monotone sur un intervalle $I$, alors pour tout $k$ dans $f(I)$ l'équation $f(x)=k$ admet **une solution unique** dans $I$.",
                 calc=lines or [r"\text{aucun intervalle ne contient } k \text{ dans son image}"],
                 result=f"Total : **{total} solution(s)**" + (" — ✓ cohérent avec la résolution." if consistent else " — ⚠️ différent du nombre trouvé ; résultat à contrôler."),
                 explain="Le tableau de variations permet de compter les solutions sans les calculer.",
                 status="prouvé" if consistent else "à contrôler")]


def position(f: Func, g_expr) -> Section:
    sec = Section("position", "8bis. Position relative")
    gf = Func.build(sp.sympify(g_expr))
    h = f.combine(gf, lambda u, v: u - v)
    keys, signs, marks, exact = scan(h, h)
    diffs = [(clean(p.expr), p.dom) for p in h.pieces]
    calc = [rf"f(x)-g(x) = {tx(e)}" + (rf" \quad (x \in {fmt_set(dm, True)})" if len(diffs) > 1 else "") for e, dm in diffs]
    sec.steps.append(Step(
        title="Différence $f(x)-g(x)$",
        rule="Pour comparer deux courbes, on étudie le **signe de $f(x)-g(x)$** : si $f(x)-g(x)>0$, $C_f$ est au-dessus de $C_g$ ; si $<0$, en dessous ; si $=0$, elles se coupent.",
        calc=calc + [rf"g(x) = {tx(g_expr)}"], result="On étudie ce signe dans le tableau suivant.", explain="La différence « mesure » l'écart vertical entre les deux courbes."))
    r = []
    for k in keys:
        if k.is_finite and h.contains(k) and h.nval(k) is not None and abs(h.nval(k)) < 1e-12:
            r.append(k)
    pts = ", ".join(f"$({tx(a)}\\ ;\\ {ptval(f, a)})$" for a in r)
    sec.steps.append(Step(title="Points d'intersection", result=("Intersections : " + pts) if r else "Les courbes **ne se coupent pas**.",
                          explain="Ce sont les points où la différence s'annule.", status="prouvé" if exact else "approché"))
    sec.tables.append(TableData("signes", "Tableau de signes de f(x) − g(x)", [ut(k) for k in keys], "f(x)−g(x)", marks, signs))
    above = [fmt_set(sp.Interval(keys[i], keys[i + 1]), True) for i, s in enumerate(signs) if s == "+"]
    below = [fmt_set(sp.Interval(keys[i], keys[i + 1]), True) for i, s in enumerate(signs) if s == "-"]
    txt = []
    if above:
        txt.append("$C_f$ est **au-dessus** de $C_g$ sur " + ", ".join(f"${a}$" for a in above))
    if below:
        txt.append("$C_f$ est **en dessous** de $C_g$ sur " + ", ".join(f"${b}$" for b in below))
    sec.steps.append(Step(title="Conclusion", result=" ; ".join(txt) + "." if txt else "Pas de comparaison possible.",
                          explain="On lit directement le signe sur chaque intervalle du tableau.", status="prouvé" if exact else "approché"))
    sec.data.update(intersections=[(a, f.val(a)) for a in r])
    return sec
