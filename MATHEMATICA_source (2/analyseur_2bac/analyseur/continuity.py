"""D. Continuité et E. Dérivabilité (étude en des points précis)."""
import sympy as sp
from sympy import oo, S
from .parser import x
from .core import Step, Section, tx, fmt_set, Func, fnum, sorted_unique

REGLE_CONT = ("$f$ est continue en $a$ (avec $a \\in D_f$) si $\\lim_{x\\to a^-}f(x)=\\lim_{x\\to a^+}f(x)=f(a)$. "
              "Continue à gauche : $\\lim_{x\\to a^-}f(x)=f(a)$ ; à droite : $\\lim_{x\\to a^+}f(x)=f(a)$.")


def auto_continuity_points(f: Func):
    """Points sensibles : bornes finies des intervalles du domaine et points de raccordement."""
    return list(f.breaks)


def auto_derivability_points(f: Func, d: Func):
    diff = f.domain - d.domain
    if isinstance(diff, sp.FiniteSet):
        return sorted_unique(list(diff.args))
    return [b for b in f.breaks if f.contains(b)]


def continuity(f: Func, points) -> Section:
    sec = Section("continuite", "4. Continuité")
    sec.steps.append(Step(
        title="Continuité sur les intervalles du domaine",
        rule="Les fonctions polynômes, rationnelles, racine carrée, exponentielle, logarithme, sinus, cosinus et tangente "
             "sont continues sur leur domaine de définition. La somme, le produit, le quotient et la composée de fonctions "
             "continues sont continues.",
        result="Sur chaque morceau, $f$ est obtenue par de telles opérations : **$f$ est continue sur chaque intervalle ouvert "
               "de son domaine et à l'intérieur de chaque morceau.** Il reste à étudier les points de raccordement et les bornes.",
        explain="Les seuls endroits « dangereux » sont les points où la formule change ou les bornes du domaine."))
    sec.data["continuity"] = {}
    for a in points:
        a = sp.sympify(a)
        fa, Lm, Lp = f.val(a), f.limit(a, "-"), f.limit(a, "+")
        calc = []
        if fa is not None:
            calc.append(rf"f({tx(a)}) = {tx(fa)}")
        else:
            calc.append(rf"{tx(a)} \notin D_f")
        for L, s_, nm in ((Lm, "-", "gauche"), (Lp, "+", "droite")):
            if f.side_piece(a, s_) is None:
                continue
            calc.append(rf"\lim_{{x\to {tx(a)}^{s_}}} f(x) = {tx(L) if L is not None else '?'}")
        def eq(L):
            return L is not None and fa is not None and sp.simplify(L - fa) == 0
        has_l, has_r = f.side_piece(a, "-") is not None, f.side_piece(a, "+") is not None
        if fa is None:
            if Lm is not None and Lp is not None and Lm == Lp and Lm.is_finite:
                res = (f"$f$ n'est pas définie en ${tx(a)}$, donc **non continue** en ce point. Mais les deux limites valent "
                       f"${tx(Lm)}$ : $f$ est **prolongeable par continuité** en posant $g({tx(a)})={tx(Lm)}$.")
                kind = "prolongeable"
            else:
                res = f"$f$ n'est pas définie en ${tx(a)}$ : **non continue** en ce point."
                kind = "non définie"
        else:
            cl, cr = (eq(Lm) if has_l else None), (eq(Lp) if has_r else None)
            if cl in (True, None) and cr in (True, None):
                res = f"**$f$ est continue en ${tx(a)}$**" + ("" if (has_l and has_r) else " (continuité sur le côté où elle est définie)") + "."
                kind = "continue"
            else:
                parts = []
                if cl:
                    parts.append("continue à gauche")
                if cr:
                    parts.append("continue à droite")
                res = f"**$f$ n'est pas continue en ${tx(a)}$**" + (f" (mais {' et '.join(parts)})" if parts else "") + "."
                kind = "discontinue"
        sec.steps.append(Step(
            title=f"Continuité en $a={tx(a)}$", rule=REGLE_CONT, calc=calc, result=res,
            explain="On compare ce que la courbe « vise » à gauche et à droite avec la valeur réelle $f(a)$ : "
                    "si tout coïncide, on peut tracer la courbe sans lever le crayon.",
            status="vérifié numériquement" if f.check_limit(a, "+", Lp) in (True, None) and f.check_limit(a, "-", Lm) in (True, None) else "à contrôler"))
        sec.data["continuity"][a] = kind
    return sec


def derivability(f: Func, d: Func, points) -> Section:
    sec = Section("derivabilite", "5. Dérivabilité")
    sec.data["deriv"] = {}
    sec.steps.append(Step(
        title="Dérivabilité sur les intervalles ouverts",
        rule="Les fonctions usuelles sont dérivables sur leur domaine (sauf $\\sqrt{u}$ là où $u=0$) ; "
             "somme, produit, quotient et composée de fonctions dérivables sont dérivables.",
        result=f"$f$ est dérivable sur $ {fmt_set(d.domain, True)} $ (domaine de $f'$).",
        explain="Pour les points restants (bornes, raccordements, annulation d'une racine), on utilise la définition avec le taux d'accroissement."))
    for a in points:
        a = sp.sympify(a)
        fa = f.val(a)
        if fa is None:
            continue
        rule = ("$f$ est dérivable en $a$ si $\\lim_{x\\to a}\\frac{f(x)-f(a)}{x-a}$ existe et est finie ; ce nombre est $f'(a)$. "
                "Dérivée à gauche / à droite : limites de gauche / de droite. Une fonction dérivable en $a$ est continue en $a$.")
        calc, res_side = [rf"f({tx(a)}) = {tx(fa)}"], {}
        for s_, nm in (("-", "gauche"), ("+", "droite")):
            p = f.side_piece(a, s_)
            if p is None:
                continue
            tau = sp.simplify((p.expr - fa) / (x - a))
            try:
                L = sp.limit(tau, x, a, s_)
                if L.has(sp.AccumBounds, sp.Limit) or L in (sp.nan, sp.zoo):
                    L = None
            except Exception:
                L = None
            res_side[s_] = L
            calc.append(rf"\lim_{{x\to {tx(a)}^{s_}}} \frac{{f(x)-f({tx(a)})}}{{x-{tx(a)}}} = \lim_{{x\to {tx(a)}^{s_}}} {tx(tau)} = {tx(L) if L is not None else '?'}")
        Ld, Lg = res_side.get("+"), res_side.get("-")
        known = [v for v in res_side.values()]
        if any(v is None for v in known):
            res, kind = "Une des limites n'a pas pu être déterminée : **on ne conclut pas**.", "indéterminé"
        elif len(res_side) == 1:
            s_, L = next(iter(res_side.items()))
            nm = "gauche" if s_ == "-" else "droite"
            if L.is_finite:
                res = f"$f$ est dérivable à {nm} en ${tx(a)}$ avec $f'_{{{'g' if s_=='-' else 'd'}}}({tx(a)})={tx(L)}$ : demi-tangente de pente ${tx(L)}$."
                kind = "demi-dérivable"
            else:
                res = (f"Le taux d'accroissement tend vers ${tx(L)}$ : $f$ n'est pas dérivable à {nm} ; "
                       f"la courbe admet une **demi-tangente verticale** en $(a, f(a))$.")
                kind = "demi-tangente verticale"
        else:
            if Lg == Ld and Lg.is_finite:
                res = f"Les deux limites sont égales : **$f$ est dérivable en ${tx(a)}$** et $f'({tx(a)})={tx(Lg)}$. La tangente a pour pente ${tx(Lg)}$."
                kind = "dérivable"
            elif Lg.is_finite and Ld.is_finite:
                res = (f"Les deux limites sont finies mais différentes : **$f$ n'est pas dérivable en ${tx(a)}$**. "
                       f"La courbe a un **point anguleux** avec deux demi-tangentes de pentes ${tx(Lg)}$ (à gauche) et ${tx(Ld)}$ (à droite).")
                kind = "point anguleux"
            elif Lg in (oo, -oo) and Ld in (oo, -oo):
                if Lg == Ld:
                    res = f"Les limites valent ${tx(Lg)}$ : $f$ n'est pas dérivable en ${tx(a)}$ ; la courbe admet une **tangente verticale** au point d'abscisse ${tx(a)}$."
                    kind = "tangente verticale"
                else:
                    res = (f"Les limites valent ${tx(Lg)}$ et ${tx(Ld)}$ : $f$ n'est pas dérivable en ${tx(a)}$ ; "
                           f"la courbe a un **point de rebroussement** (deux demi-tangentes verticales).")
                    kind = "rebroussement"
            else:
                res = (f"$f$ n'est pas dérivable en ${tx(a)}$ : demi-tangente de pente ${tx(Lg)}$ à gauche et de pente ${tx(Ld)}$ à droite "
                       "(l'une des deux est verticale).")
                kind = "non dérivable"
        sec.steps.append(Step(title=f"Dérivabilité en $a={tx(a)}$", rule=rule, calc=calc, result=res,
                              explain="Le taux d'accroissement est la pente de la droite qui joint $(a,f(a))$ et $(x,f(x))$. "
                                      "Sa limite est la pente de la tangente.", status="prouvé (limites calculées par SymPy)"))
        sec.data["deriv"][a] = dict(kind=kind, left=Lg, right=Ld)
    return sec
