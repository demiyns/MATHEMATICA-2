"""M. Fonction réciproque."""
import sympy as sp
from sympy import oo
from .parser import x, y
from .core import (solve_with_timeout, Step, Section, tx, ut, fmt_set, Func, scan, fnum, real_roots, clean, probe_between, components)
from .derivatives import sample_points
from .tables import TableData
from .variations import _same


def monotone_intervals(f: Func, d: Func):
    """Intervalles maximaux sur lesquels f est continue et strictement monotone."""
    keys, signs, marks, exact = scan(d, f)
    runs = []
    for i, s in enumerate(signs):
        if s not in ("+", "-"):
            runs.append(None)
            continue
        a, b = keys[i], keys[i + 1]
        sense = 1 if s == "+" else -1
        prev = runs[-1] if runs else None
        joined = (prev is not None and prev["sense"] == sense and a.is_finite and f.contains(a)
                  and _same(f.val(a), f.limit(a, "-")) and _same(f.val(a), f.limit(a, "+")))
        if joined:
            prev["end"] = b
            runs.append(prev)
        else:
            runs.append(dict(start=a, end=b, sense=sense))
    out, seen = [], []
    for r in runs:
        if r is not None and not any(r is q for q in seen):
            seen.append(r)
            a, b = r["start"], r["end"]
            lo_open = not (a.is_finite and f.contains(a) and _same(f.val(a), f.limit(a, "+")))
            ro_open = not (b.is_finite and f.contains(b) and _same(f.val(b), f.limit(b, "-")))
            out.append(dict(I=sp.Interval(a, b, lo_open, ro_open), sense=r["sense"]))
    return out, keys, signs, marks


def _end_value(f, I, side):
    """Valeur (ou limite) de f à l'extrémité gauche/droite de I."""
    pt = I.start if side == "L" else I.end
    closed = not (I.left_open if side == "L" else I.right_open)
    if closed and pt.is_finite:
        return f.val(pt)
    return f.limit(pt, "+" if side == "L" else "-")


def study(f: Func, d: Func, I_user=None, b_user=None) -> Section:
    sec = Section("reciproque", "13. Fonction réciproque")
    cands, keys, signs, marks = monotone_intervals(f, d)
    if not cands:
        sec.steps.append(Step(title="Existence", result="Aucun intervalle de stricte monotonie n'a été trouvé : **on ne peut pas affirmer que $f$ admet une fonction réciproque**.",
                              status="non déterminé"))
        return sec
    lst = ", ".join(f"${fmt_set(c['I'], True)}$ ({'croissante' if c['sense'] > 0 else 'décroissante'})" for c in cands)
    sec.steps.append(Step(
        title="Intervalles où $f$ est continue et strictement monotone",
        rule="**Théorème de la bijection** : si $f$ est continue et strictement monotone sur un intervalle $I$, alors $f$ réalise une bijection de $I$ sur $J=f(I)$. "
             "Elle admet donc une fonction réciproque $f^{-1}:J\\to I$, continue, de même sens de variation que $f$.",
        result=f"D'après le tableau de variations, $f$ est continue et strictement monotone sur : {lst}.",
        explain="Une fonction a une réciproque seulement si chaque valeur de $y$ est atteinte **une seule fois** : c'est le cas quand $f$ est strictement monotone.",
        status="prouvé"))
    chosen = None
    if I_user is not None:
        for c in cands:
            if I_user.is_subset(c["I"]):
                chosen = dict(I=I_user, sense=c["sense"])
                break
        if chosen is None:
            sec.steps.append(Step(
                title=f"Intervalle choisi $I={fmt_set(I_user, True)}$",
                result="$f$ n'est **pas** continue et strictement monotone sur cet intervalle (voir la liste ci-dessus) : "
                       "**on ne peut pas affirmer que $f$ y est bijective ni qu'elle y admet une réciproque.** Choisissez un intervalle contenu dans l'un des précédents.",
                explain="Si $f$ change de sens de variation dans $I$, une même valeur est atteinte deux fois.", status="prouvé"))
            return sec
    else:
        def size(c):
            a, b = c["I"].start, c["I"].end
            return (1e9 if not (a.is_finite and b.is_finite) else fnum(b) - fnum(a))
        chosen = max(cands, key=size)
    I, sense = chosen["I"], chosen["sense"]
    A, B = _end_value(f, I, "L"), _end_value(f, I, "R")
    if A is None or B is None:
        sec.steps.append(Step(title="Image $J=f(I)$", result="Les valeurs ou limites aux bornes n'ont pas pu être déterminées : l'image $J$ n'est pas calculable automatiquement.", status="non déterminé"))
        return sec
    lo, hi = (A, B) if sense > 0 else (B, A)
    lo_open = (I.left_open if sense > 0 else I.right_open) or not lo.is_finite
    hi_open = (I.right_open if sense > 0 else I.left_open) or not hi.is_finite
    J = sp.Interval(lo, hi, lo_open, hi_open)
    sec.steps.append(Step(
        title=f"Intervalle choisi et son image",
        rule="Si $f$ est continue et strictement " + ("croissante" if sense > 0 else "décroissante") + f" sur $I$, alors $f(I)$ est l'intervalle dont les bornes sont les valeurs (ou limites) de $f$ aux extrémités de $I$.",
        calc=[rf"I = {fmt_set(I, True)}", rf"f(I) = J = {fmt_set(J, True)}"],
        result=f"$f$ est une **bijection de $I={fmt_set(I, True)}$ sur $J={fmt_set(J, True)}$**. Donc $f^{{-1}}$ est définie sur $J$ (son domaine) et à valeurs dans $I$ (son image).",
        explain="Chaque $y\\in J$ a exactement un antécédent dans $I$." + (" (Intervalle choisi automatiquement : le plus grand ; vous pouvez en indiquer un autre.)" if I_user is None else ""),
        status="prouvé"))
    # expression explicite
    piece = next((p for p in f.pieces if I.is_subset(p.dom)), None)
    inv = None
    if piece is not None:
        cand = solve_with_timeout(sp.Eq(piece.expr, y))
        ys = sample_points(J, 2)
        for c in cand:
            good = True
            for ys_ in ys:
                try:
                    v = sp.N(c.subs(y, ys_), 30)
                    if not v.is_real or not I.contains(sp.nsimplify(v, rational=False)) and not (fnum(I.start) <= float(v) <= fnum(I.end)):
                        good = False; break
                    if abs(float(sp.N(piece.expr.subs(x, v), 30)) - float(ys_)) > 1e-9:
                        good = False; break
                except Exception:
                    good = False; break
            if good:
                cc = clean(c)
                # on écarte les formules hors programme (Lambert, Cardan...) ou trop lourdes
                if cc.has(sp.LambertW) or sp.count_ops(cc) > 25:
                    continue
                inv = cc
                break
    if inv is not None:
        ok = sp.simplify(piece.expr.subs(x, inv) - y) == 0
        sec.steps.append(Step(
            title="Expression de $f^{-1}(x)$",
            rule="Pour $y\\in J$, on résout l'équation $f(x)=y$ d'inconnue $x\\in I$ ; l'unique solution est $f^{-1}(y)$. Puis on remplace $y$ par $x$.",
            calc=[rf"f(x) = y \iff {tx(piece.expr)} = y", rf"\iff x = {tx(inv)}", rf"f^{{-1}}(x) = {tx(inv.subs(y, x))} \quad (x \in {fmt_set(J, True)})"],
            result=f"$f^{{-1}}(x) = {tx(inv.subs(y, x))}$ pour $x\\in {fmt_set(J, True)}$.",
            explain="On « isole » $x$ en fonction de $y$ : c'est la formule de la réciproque. On choisit la solution qui appartient bien à $I$.",
            status="prouvé (vérification $f(f^{-1}(y))=y$ symbolique ✓)" if ok else "vérifié numériquement (composée contrôlée en plusieurs points)"))
    else:
        sec.steps.append(Step(
            title="Expression de $f^{-1}(x)$",
            result="Pas d'expression explicite simple de $f^{-1}$ trouvée par SymPy (formule inexistante, trop complexe ou temps dépassé). **La réciproque existe quand même** (théorème de la bijection) ; "
                   "on peut la tracer par symétrie et calculer sa dérivée en un point.",
            explain="Exister n'est pas la même chose que s'écrire avec une formule simple.", status="prouvé (existence) ; formule non disponible"))
    # variations de f^-1
    s_ch = "+" if sense > 0 else "-"
    vals = [(ut(I.start if sense > 0 else I.end), None), (ut(I.end if sense > 0 else I.start), None)]
    sec.tables.append(TableData("variations", "Tableau de variations de f⁻¹", [ut(lo), ut(hi)], "(f⁻¹)'(x)", ["", ""], [s_ch],
                                "f⁻¹", ["↗" if sense > 0 else "↘"], vals))
    sec.steps.append(Step(title="Variations de $f^{-1}$",
                          rule="$f^{-1}$ a le **même sens de variation** que $f$.",
                          result=f"$f$ est strictement {'croissante' if sense > 0 else 'décroissante'} sur $I$, donc $f^{{-1}}$ est strictement {'croissante' if sense > 0 else 'décroissante'} sur $J$.",
                          explain="Les bornes de $J$ correspondent aux bornes de $I$ (échangées si $f$ est décroissante)."))
    # dérivée
    crit = [k for i, k in enumerate(keys) if k.is_finite and I.contains(k) and f.contains(k)
            and marks[i] in ("0", "‖") and k not in (I.start, I.end)]
    crit_y = [f.val(k) for k in crit]
    lines = [r"(f^{-1})'(x) = \dfrac{1}{f'\left(f^{-1}(x)\right)}"]
    if inv is not None:
        dinv = clean(sp.diff(inv, y))
        lines.append(rf"(f^{{-1}})'(x) = {tx(dinv.subs(y, x))}")
    exc = (" $f^{-1}$ n'est pas dérivable en " + ", ".join(f"${tx(v)}$" for v in crit_y) + " (là où $f'(f^{-1}(x))=0$ : tangente verticale pour $C_{f^{-1}}$).") if crit else ""
    sec.steps.append(Step(
        title="Dérivée de $f^{-1}$",
        rule="Si $f$ est dérivable sur $I$ et $f'(x)\\neq 0$, alors $f^{-1}$ est dérivable en $b=f(a)$ et $(f^{-1})'(b)=\\dfrac{1}{f'(a)}=\\dfrac{1}{f'(f^{-1}(b))}$.",
        calc=lines, result="$f^{-1}$ est dérivable sur $J$ privé des points $b$ tels que $f'(f^{-1}(b))=0$." + exc,
        explain="Si la courbe de $f$ a une pente $m$ en un point, celle de $f^{-1}$ (symétrique) a la pente $1/m$ au point symétrique.", status="prouvé"))
    # dérivée en un point
    a0, b0 = None, None
    if piece is not None:
        if b_user is not None and J.contains(b_user):
            b0 = b_user
            try:
                r, _ = real_roots(piece.expr - b0, I)
                a0 = r[0] if r else None
            except Exception:
                a0 = None
        else:
            for t in (0, 1, 2, -1, 3, -2, sp.Rational(1, 2), 4):
                t = sp.sympify(t)
                if I.contains(t) and I.interior.contains(t) and f.val(t) is not None and d.contains(t) and d.nval(t) not in (None, 0.0):
                    a0, b0 = t, f.val(t)
                    break
    if a0 is not None and d.contains(a0):
        m = d.val(a0)
        if m == 0:
            res = f"$f'({tx(a0)})=0$ : $f^{{-1}}$ **n'est pas dérivable** en $b={tx(b0)}$ (tangente verticale)."
        else:
            res = f"$(f^{{-1}})'({tx(b0)}) = \\dfrac{{1}}{{f'({tx(a0)})}} = \\dfrac{{1}}{{{tx(m)}}} = {tx(1 / m)}$"
        sec.steps.append(Step(
            title=f"Calcul de $(f^{{-1}})'({tx(b0)})$",
            rule="$(f^{-1})'(b)=\\dfrac{1}{f'(a)}$ où $a=f^{-1}(b)$, c'est-à-dire $f(a)=b$.",
            calc=[rf"f(a)={tx(b0)} \iff a = {tx(a0)} \quad (a \in I)", rf"f'({tx(a0)}) = {tx(m)}"],
            result=res, explain="On cherche d'abord l'antécédent $a$ de $b$ (c'est $f^{-1}(b)$), puis on inverse la pente $f'(a)$.", status="prouvé"))
    sec.steps.append(Step(
        title="Représentation graphique",
        rule="Les courbes $C_f$ et $C_{f^{-1}}$ sont **symétriques par rapport à la droite $y=x$** (première bissectrice) dans un repère orthonormé.",
        result="Le graphe de $f^{-1}$ est tracé dans la section « Courbe représentative » (case « Afficher la réciproque »).",
        explain="Un point $(a,b)$ de $C_f$ devient $(b,a)$ sur $C_{f^{-1}}$."))
    sec.data["inverse"] = dict(I=I, J=J, sense=sense, expr=inv, piece=piece)
    return sec
