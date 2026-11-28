"""I. Signe de f' et variations — K. Concavité et points d'inflexion — tableaux."""
import sympy as sp
from sympy import oo
from .parser import x
from .core import (Step, Section, tx, ut, fmt_set, Func, scan, probe_between, fnum, sgn_char, real_roots)
from .tables import TableData


def _same(a, b):
    if a is None or b is None:
        return False
    if a in (oo, -oo) or b in (oo, -oo):
        return a == b
    return sp.simplify(a - b) == 0


def cells(f: Func, keys, signs):
    """Valeurs à afficher sous chaque point : (gauche, droite|None) + note éventuelle."""
    out, notes = [], []
    n = len(keys)
    for i, k in enumerate(keys):
        L = f.limit(k, "-") if (i > 0 and signs[i - 1] != "" and k != -oo) else None
        R = f.limit(k, "+") if (i < n - 1 and signs[i] != "" and k != oo) else None
        left_exists = i > 0 and signs[i - 1] != ""
        right_exists = i < n - 1 and signs[i] != ""
        val = f.val(k) if k.is_finite else None
        sides = [(v, e) for v, e in ((L, left_exists), (R, right_exists)) if e]
        if any(v is None for v, _ in sides):
            out.append(("?", None)); notes.append(f"limite non déterminée en {ut(k)}")
            continue
        if val is not None and all(_same(v, val) for v, _ in sides):
            out.append((ut(val), None)); continue
        if val is not None:
            notes.append(f"f({ut(k)}) = {ut(val)} (valeur isolée : f est discontinue en ce point)")
        vals = [v for v, _ in sides]
        if not vals:
            out.append((ut(val), None) if val is not None else ("", None)); continue
        if len(vals) == 1:
            out.append((ut(vals[0]), None))
        else:
            out.append((ut(vals[0]), None) if _same(vals[0], vals[1]) else (ut(vals[0]), ut(vals[1])))
    return out, notes


def _test_lines(h: Func, keys, signs, name):
    lines = []
    for i, s in enumerate(signs):
        if s == "":
            continue
        x0 = probe_between(keys[i], keys[i + 1])
        v = h.val(x0)
        lines.append(rf"{name}({tx(x0)}) = {tx(v)} {'>' if s == '+' else '<' if s == '-' else '='} 0 \Rightarrow {name}\ {'>0' if s == '+' else '<0'}\text{{ sur }} {_ivl(keys[i], keys[i + 1])}"
                     if v is not None else "")
    return [l for l in lines if l]


def _ivl(a, b):
    return rf"\left]{tx(a)}, {tx(b)}\right["


def _zeros_step(h: Func, name, exact_note=True):
    calc, res_txt, allr, exact = [], [], [], True
    for p in h.pieces:
        if p.expr.is_number:
            continue
        r, ex = real_roots(p.expr, p.dom)
        exact &= ex
        allr += r
        head = rf"{name}(x)=0 \iff {tx(p.expr)}=0" + (rf" \quad (x \in {fmt_set(p.dom, True)})" if len(h.pieces) > 1 else "")
        calc.append(head)
        calc.append(rf"\iff x \in \{{{', '.join(tx(v) for v in r)}\}}" if r else r"\text{Aucune solution}")
    return calc, allr, exact


def variations(f: Func, d: Func) -> Section:
    sec = Section("variations", "8. Tableau de variations")
    keys, signs, marks, exact = scan(d, f)
    calc0, roots, ex0 = _zeros_step(d, "f'")
    sec.steps.append(Step(
        title="Résolution de $f'(x)=0$",
        rule="Les extremums locaux (ou points à tangente horizontale) se trouvent parmi les solutions de $f'(x)=0$ et les points où $f'$ n'existe pas.",
        calc=calc0, result="Solutions : " + (", ".join(f"${tx(r)}$" for r in roots) if roots else "aucune") + ("" if ex0 else " (valeurs **approchées** : SymPy n'a pas trouvé de solution exacte)."),
        explain="On cherche où la tangente est horizontale.", status="prouvé" if ex0 else "approché"))
    tl = _test_lines(d, keys, signs, "f'")
    sec.steps.append(Step(
        title="Signe de $f'(x)$ sur chaque intervalle",
        rule="Sur un intervalle où $f'$ est continue et ne s'annule pas, $f'$ garde un signe constant (théorème des valeurs intermédiaires). "
             "On le trouve en calculant $f'$ en un point de l'intervalle. Si $f'>0$, $f$ est strictement croissante ; si $f'<0$, strictement décroissante.",
        calc=tl, result="Voir le tableau ci-dessous.",
        explain="Les points critiques découpent le domaine en intervalles ; on teste un nombre dans chacun."))
    vals, notes = cells(f, keys, signs)
    arrows = ["↗" if s == "+" else "↘" if s == "-" else "→" if s == "0" else "" for s in signs]
    tab = TableData("variations", "Tableau de variations de f", [ut(k) for k in keys], "f'(x)", marks, signs,
                    "f", arrows, vals, notes)
    sec.tables.append(tab)
    # extremums
    ext, lines = [], []
    for i in range(1, len(keys) - 1):
        a, bef, aft = keys[i], signs[i - 1], signs[i]
        if not f.contains(a) or bef == "" or aft == "":
            continue
        L, R, v = f.limit(a, "-"), f.limit(a, "+"), f.val(a)
        cont = _same(L, v) and _same(R, v)
        if bef == "+" and aft == "-" and cont:
            ext.append(("max", a, v)); lines.append(f"**maximum local** en $x={tx(a)}$ : $f({tx(a)})={tx(v)}$")
        elif bef == "-" and aft == "+" and cont:
            ext.append(("min", a, v)); lines.append(f"**minimum local** en $x={tx(a)}$ : $f({tx(a)})={tx(v)}$")
        elif bef == aft and marks[i] == "0":
            ext.append(("palier", a, v)); lines.append(f"en $x={tx(a)}$ : tangente horizontale mais **pas d'extremum** ($f'$ ne change pas de signe)")
    inc = [fmt_set(sp.Interval(keys[i], keys[i + 1]), True) for i, s in enumerate(signs) if s == "+"]
    dec = [fmt_set(sp.Interval(keys[i], keys[i + 1]), True) for i, s in enumerate(signs) if s == "-"]
    summary = []
    if inc:
        summary.append("$f$ est strictement croissante sur " + ", ".join(f"${i}$" for i in inc))
    if dec:
        summary.append("$f$ est strictement décroissante sur " + ", ".join(f"${i}$" for i in dec))
    sec.steps.append(Step(
        title="Conclusion : variations et extremums",
        result=" ; ".join(summary) + ("." if summary else "") + ("  \n" + " ; ".join(lines) + "." if lines else "  \nIl n'y a pas d'extremum local."),
        explain="Un maximum local est un sommet de la courbe ($f'$ passe de $+$ à $-$), un minimum local est un creux ($f'$ passe de $-$ à $+$).",
        status="prouvé" if exact else "approché"))
    sec.data.update(keys=keys, signs=signs, marks=marks, extrema=ext, exact=exact)
    return sec


def concavity(f: Func, d: Func, d2: Func) -> tuple:
    """Retourne (section concavité, section points d'inflexion)."""
    sec = Section("concavite", "10. Concavité")
    keys, signs, marks, exact = scan(d2, f)
    calc0, roots, ex0 = _zeros_step(d2, "f''")
    sec.steps.append(Step(
        title="Résolution de $f''(x)=0$",
        rule="Si $f''>0$ sur un intervalle, $C_f$ est **convexe** (au-dessus de ses tangentes, forme $\\cup$) ; si $f''<0$, $C_f$ est **concave** (en dessous de ses tangentes, forme $\\cap$). "
             "Un point d'inflexion est un point où $f''$ s'annule **en changeant de signe**.",
        calc=calc0, result="Solutions : " + (", ".join(f"${tx(r)}$" for r in roots) if roots else "aucune") + ("" if ex0 else " (approchées)."),
        explain="On étudie comment la courbe « tourne » : vers le haut (convexe) ou vers le bas (concave).", status="prouvé" if ex0 else "approché"))
    sec.steps.append(Step(title="Signe de $f''(x)$", calc=_test_lines(d2, keys, signs, "f''"),
                          result="Voir le tableau de concavité.", explain="Même méthode que pour $f'$ : on teste un point dans chaque intervalle."))
    vals, notes = cells(f, keys, signs)
    shapes = ["∪" if s == "+" else "∩" if s == "-" else "→" if s == "0" else "" for s in signs]
    sec.tables.append(TableData("concavite", "Tableau de concavité de f", [ut(k) for k in keys], "f''(x)", marks, signs, "C_f", shapes, vals, notes))
    conv = [fmt_set(sp.Interval(keys[i], keys[i + 1]), True) for i, s in enumerate(signs) if s == "+"]
    conc = [fmt_set(sp.Interval(keys[i], keys[i + 1]), True) for i, s in enumerate(signs) if s == "-"]
    parts = []
    if conv:
        parts.append("$C_f$ est **convexe** sur " + ", ".join(f"${c}$" for c in conv))
    if conc:
        parts.append("$C_f$ est **concave** sur " + ", ".join(f"${c}$" for c in conc))
    sec.steps.append(Step(title="Conclusion", result=" ; ".join(parts) + "." if parts else "Pas d'intervalle de concavité déterminé.",
                          explain="Convexe = la courbe est au-dessus de ses tangentes ; concave = en dessous.", status="prouvé" if exact else "approché"))
    # inflexions
    inf = Section("inflexion", "11. Points d'inflexion")
    pts = []
    for i in range(1, len(keys) - 1):
        a, bef, aft = keys[i], signs[i - 1], signs[i]
        if bef in ("+", "-") and aft in ("+", "-") and bef != aft and f.contains(a):
            v = f.val(a)
            if d.contains(a):
                m = d.val(a)
                pts.append((a, v, True))
                inf.steps.append(Step(
                    title=f"Point d'inflexion d'abscisse $x={tx(a)}$",
                    rule="$f''$ s'annule en $a$ en **changeant de signe** et $f$ est dérivable en $a$ : $I(a,f(a))$ est un point d'inflexion (la courbe traverse sa tangente).",
                    calc=[rf"f({tx(a)}) = {tx(v)}", rf"f'({tx(a)}) = {tx(m)}"],
                    result=f"**$I({tx(a)}\\ ;\\ {tx(v)})$ est un point d'inflexion.**",
                    explain="C'est l'endroit où la courbe change de forme (de $\\cup$ à $\\cap$ ou l'inverse)."))
            else:
                inf.steps.append(Step(
                    title=f"Changement de concavité en $x={tx(a)}$ (sans dérivée)",
                    result=f"La concavité change en $x={tx(a)}$ mais $f$ n'est pas dérivable en ce point (point anguleux, rebroussement ou tangente verticale, voir la section « Dérivabilité »). "
                           "**On ne le déclare pas point d'inflexion** sans étude de la tangente.",
                    explain="Un point d'inflexion exige une tangente (éventuellement verticale) que la courbe traverse.", status="à étudier"))
    if not pts:
        inf.steps.append(Step(title="Points d'inflexion", result="**Aucun point d'inflexion** : $f''$ ne change jamais de signe.",
                              explain="La courbe garde la même concavité sur chaque intervalle du domaine."))
    inf.data["inflexions"] = pts
    sec.data.update(keys=keys, signs=signs)
    return sec, inf


def sign_section(f: Func) -> Section:
    """Tableau de signes de f(x) sur son domaine."""
    sec = Section("signes", "Tableau de signes")
    keys, signs, marks, exact = scan(f, f)
    calc, roots, ex = _zeros_step(f, "f")
    sec.steps.append(Step(
        title="Zéros de $f$",
        rule="Pour étudier le signe de $f(x)$, on cherche d'abord où $f$ s'annule, puis on teste un point dans chaque intervalle "
             "(le signe ne change qu'aux zéros ou aux valeurs interdites).",
        calc=calc, result="Zéros : " + (", ".join(f"${tx(r)}$" for r in roots) if roots else "aucun") + ("" if ex else " (valeurs **approchées**)."),
        explain="Les zéros sont les abscisses des points où la courbe touche l'axe $(Ox)$.", status="prouvé" if ex else "approché"))
    sec.tables.append(TableData("signes", "Tableau de signes de f(x)", [ut(k) for k in keys], "f(x)", marks, signs))
    pos = [fmt_set(sp.Interval(keys[i], keys[i + 1]), True) for i, s_ in enumerate(signs) if s_ == "+"]
    neg = [fmt_set(sp.Interval(keys[i], keys[i + 1]), True) for i, s_ in enumerate(signs) if s_ == "-"]
    parts = []
    if pos:
        parts.append("$f(x)>0$ sur " + ", ".join(f"${a}$" for a in pos) + " ($C_f$ au-dessus de $(Ox)$)")
    if neg:
        parts.append("$f(x)<0$ sur " + ", ".join(f"${a}$" for a in neg) + " ($C_f$ en dessous de $(Ox)$)")
    sec.steps.append(Step(title="Conclusion", result=" ; ".join(parts) + "." if parts else "Signe non déterminé.",
                          explain="On lit le signe de $f$ sur chaque intervalle du tableau.", status="prouvé" if exact else "approché"))
    return sec
