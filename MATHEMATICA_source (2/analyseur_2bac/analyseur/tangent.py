"""J. Tangente en un point d'abscisse a."""
import sympy as sp
from .parser import x
from .core import Step, Section, tx, Func, clean
from . import continuity


def study(f: Func, d: Func, d2: Func, a) -> Section:
    sec = Section("tangente", "9. Tangente")
    a = sp.sympify(a)
    fa = f.val(a)
    if fa is None:
        sec.steps.append(Step(title=f"Tangente en $a={tx(a)}$", result=f"${tx(a)}\\notin D_f$ : il n'y a pas de point de $C_f$ d'abscisse ${tx(a)}$, donc pas de tangente.",
                              explain="On ne peut pas tracer de tangente là où la fonction n'existe pas."))
        return sec
    rule = ("L'équation de la tangente à $C_f$ au point d'abscisse $a$ est $T : y = f'(a)\\,(x-a) + f(a)$, "
            "valable si $f$ est dérivable en $a$.")
    if d.contains(a):
        m = d.val(a)
        T = sp.expand(m * (x - a) + fa)
        calc = [rf"f({tx(a)}) = {tx(fa)}", rf"f'(x) = {tx(d.piece_at(a).expr)}", rf"f'({tx(a)}) = {tx(m)}",
                rf"T : y = {tx(m)}\,(x - {tx(a)}) + {tx(fa)}", rf"T : y = {tx(T)}"]
        res = f"**$T : y = {tx(T)}$**"
        pos = ""
        if d2.contains(a):
            s = d2.val(a)
            sg = d2.nval(a)
            if sg is not None and sg > 0:
                pos = f" Comme $f''({tx(a)})={tx(s)}>0$, $C_f$ est localement **au-dessus** de $T$ (convexe)."
            elif sg is not None and sg < 0:
                pos = f" Comme $f''({tx(a)})={tx(s)}<0$, $C_f$ est localement **en dessous** de $T$ (concave)."
            else:
                pos = " $f''(a)=0$ : la position locale dépend du signe de $f''$ autour de $a$ (point d'inflexion possible)."
        sec.steps.append(Step(title=f"Tangente en $a={tx(a)}$", rule=rule, calc=calc, result=res + pos,
                              explain="On calcule la pente $f'(a)$ puis on utilise la formule : la tangente passe par $(a, f(a))$ avec cette pente.",
                              status="prouvé"))
        sec.data["tangent"] = dict(type="line", m=m, p=sp.expand(T - m * x), a=a, fa=fa)
        return sec
    # f' non définie : étude par le taux d'accroissement
    cs = continuity.derivability(f, d, [a])
    sec.steps += cs.steps[1:]
    info = cs.data["deriv"].get(a)
    if info is None:
        return sec
    k = info["kind"]
    if k == "dérivable":
        m = info["left"]
        T = sp.expand(m * (x - a) + fa)
        sec.steps.append(Step(title="Équation de la tangente", rule=rule, calc=[rf"T : y = {tx(m)}(x-{tx(a)}) + {tx(fa)}"], result=f"**$T : y = {tx(T)}$**",
                              explain="La dérivée en $a$ existe, on applique la formule."))
        sec.data["tangent"] = dict(type="line", m=m, p=sp.expand(T - m * x), a=a, fa=fa)
    elif k in ("point anguleux", "non dérivable", "demi-dérivable"):
        lines, halves = [], []
        for nm, m in (("gauche", info["left"]), ("droite", info["right"])):
            if m is not None and m.is_finite:
                Tm = sp.expand(m * (x - a) + fa)
                lines.append(rf"\text{{demi-tangente à {nm} : }} y = {tx(Tm)}")
                halves.append(dict(m=m, p=sp.expand(Tm - m * x), side=nm))
        sec.steps.append(Step(title="Demi-tangentes", rule="En un point où $f$ n'est dérivable qu'à gauche et/ou à droite, la courbe a une demi-tangente de chaque côté : $y=f'_{g/d}(a)(x-a)+f(a)$.",
                              calc=lines, result="Il n'y a **pas de tangente unique** en ce point ; voir les demi-tangentes ci-dessus.",
                              explain="La courbe « casse » : elle a deux directions différentes à gauche et à droite."))
        sec.data["tangent"] = dict(type="halves", halves=halves, a=a, fa=fa)
    elif "verticale" in k or k == "rebroussement":
        sec.steps.append(Step(title="Tangente verticale", result=f"La courbe admet en ce point une tangente (ou demi-tangente) **verticale** d'équation $x={tx(a)}$.",
                              explain="La pente est infinie : la tangente est une droite verticale."))
        sec.data["tangent"] = dict(type="vertical", a=a, fa=fa)
    return sec
