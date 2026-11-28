"""B. Parité."""
import sympy as sp
from .parser import x
from .core import Step, Section, fmt_set, tx, Func, ut


def _zero(e) -> bool:
    try:
        return sp.simplify(e) == 0 or bool(sp.sympify(e).equals(0))
    except Exception:
        return False


def study(f: Func) -> Section:
    sec = Section("parite", "2. Parité")
    neg = sp.imageset(sp.Lambda(x, -x), f.domain)
    sym = (neg - f.domain) == sp.S.EmptySet and (f.domain - neg) == sp.S.EmptySet
    sec.steps.append(Step(
        title="Étape 1 : le domaine est-il symétrique par rapport à 0 ?",
        rule="Pour que $f$ soit paire ou impaire, il faut d'abord : pour tout $x \\in D_f$, on a $-x \\in D_f$.",
        calc=[rf"D_f = {fmt_set(f.domain, True)}", rf"-D_f = \{{-x \mid x \in D_f\}} = {fmt_set(neg, True)}"],
        result="Le domaine est symétrique par rapport à 0 ✓." if sym else "Le domaine n'est pas symétrique par rapport à 0.",
        explain="Si $x$ est dans le domaine mais pas $-x$, on ne peut même pas comparer $f(-x)$ et $f(x)$."))
    if not sym:
        sec.steps.append(Step(
            title="Conclusion", result="$f$ n'est **ni paire ni impaire**.",
            explain="Le domaine n'est pas symétrique : c'est suffisant pour conclure."))
        sec.data["parity"] = "aucune"
        return sec
    # comparaison morceau par morceau : pour x dans p.dom, -x est dans le morceau q
    even = odd = True
    calc = []
    for p in f.pieces:
        for q in f.pieces:
            if sp.imageset(sp.Lambda(x, -x), p.dom).intersect(q.dom) == sp.S.EmptySet:
                continue
            g = q.expr.subs(x, -x)
            calc.append(rf"f(-x) = {tx(sp.simplify(g))}" if len(f.pieces) == 1 else
                        rf"\text{{si }} x\in {fmt_set(p.dom, True)} : f(-x) = {tx(sp.simplify(g))}")
            even &= _zero(g - p.expr)
            odd &= _zero(g + p.expr)
    if len(f.pieces) == 1:
        e = f.pieces[0].expr
        g = sp.simplify(e.subs(x, -x))
        calc += [rf"f(-x) - f(x) = {tx(sp.simplify(g - e))}", rf"f(-x) + f(x) = {tx(sp.simplify(g + e))}"]
    sec.steps.append(Step(
        title="Étape 2 : comparer $f(-x)$ avec $f(x)$",
        rule="$f$ est paire si $f(-x)=f(x)$ ; $f$ est impaire si $f(-x)=-f(x)$ (pour tout $x\\in D_f$).",
        calc=calc,
        result=("$f(-x)=f(x)$ : **f est paire**." if even else "$f(-x)=-f(x)$ : **f est impaire**." if odd
                else "Ni $f(-x)=f(x)$ ni $f(-x)=-f(x)$ : **f n'est ni paire ni impaire**."),
        explain="On remplace $x$ par $-x$ dans l'expression et on simplifie.",
        status="prouvé"))
    if even and odd:
        kind = "paire et impaire (fonction nulle)"
    elif even:
        kind = "paire"
    elif odd:
        kind = "impaire"
    else:
        kind = "aucune"
        for a in (1, 2, 3, sp.Rational(1, 2), 5):
            if f.val(a) is not None and f.val(-a) is not None and f.val(-a) != f.val(a) and f.val(-a) != -f.val(a):
                sec.steps.append(Step(
                    title="Contre-exemple",
                    calc=[rf"f({a}) = {tx(f.val(a))}", rf"f(-{a}) = {tx(f.val(-a))}"],
                    result=rf"$f(-{a}) \neq f({a})$ et $f(-{a}) \neq -f({a})$ : cela prouve que $f$ n'est ni paire ni impaire.",
                    explain="Un seul exemple qui échoue suffit pour montrer qu'une propriété est fausse."))
                break
    label = {"aucune": "ni paire ni impaire"}.get(kind, kind)
    graph = {"paire": "La courbe $C_f$ est symétrique par rapport à l'axe des ordonnées $(Oy)$. On peut étudier $f$ sur $D_f \\cap [0,+\\infty[$ seulement.",
             "impaire": "La courbe $C_f$ est symétrique par rapport à l'origine $O$. On peut étudier $f$ sur $D_f \\cap [0,+\\infty[$ seulement.",
             "aucune": "Aucune symétrie particulière (axe ou centre) n'est garantie par la parité."}.get(kind, "$f=0$.")
    sec.steps.append(Step(title="Conclusion", result=f"$f$ est **{label}**. " + graph,
                          explain="La parité permet de réduire l'étude et de compléter la courbe par symétrie."))
    sec.data["parity"] = kind
    return sec
