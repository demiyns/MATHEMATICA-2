"""Orchestrateur : enchaîne toutes les études et rassemble les résultats."""
from __future__ import annotations
import re
from dataclasses import dataclass, field
import sympy as sp
from sympy import S
from .parser import x, MathInputError, parse_function, parse_number, parse_condition, parse_interval
from .core import Func, Section, Step, Unsupported, tx, fmt_set, real_roots, ptval
from . import (domain, parity, limits, continuity, derivatives, asymptotes, variations, tangent, equations, inverse)

ORDER = [("domaine", "Domaine de définition"), ("parite", "Parité"), ("limites", "Limites"),
         ("continuite", "Continuité"), ("derivabilite", "Dérivabilité"), ("derivees", "Dérivée première et seconde"),
         ("asymptotes", "Branches infinies"), ("position", "Position relative"), ("signes", "Tableau de signes"), ("variations", "Tableau de variations"),
         ("tangente", "Tangente"), ("concavite", "Concavité"), ("inflexion", "Points d'inflexion"),
         ("equations", "Résolution d'équations"), ("reciproque", "Fonction réciproque"), ("courbe", "Courbe représentative")]
KEYS = [k for k, _ in ORDER]


@dataclass
class Params:
    expr: str = ""
    pieces: list = None            # [(expression, condition)] pour une fonction définie par morceaux
    restrict: str = ""             # intervalle d'étude, ex. "[0 ; pi]"
    points: str = ""               # points pour continuité / dérivabilité, ex. "0, 1"
    tangent_a: str = ""
    g_expr: str = "x"              # fonction de comparaison
    ks: str = ""                   # valeurs k pour f(x)=k
    rhs_g: str = ""                # g(x) pour f(x)=g(x)
    inv_interval: str = ""
    inv_point: str = ""
    studies: set = None


@dataclass
class Result:
    func: Func = None
    d: Func = None
    d2: Func = None
    sections: list = field(default_factory=list)
    asym: list = field(default_factory=list)
    special: list = field(default_factory=list)
    tangent: dict = None
    g2: Func = None
    inverse: dict = None
    title_tex: str = ""
    warnings: list = field(default_factory=list)


def _numbers(s):
    return [parse_number(t) for t in re.split(r"[;,]", s) if t.strip()] if s and s.strip() else []


def build_function(p: Params):
    R = parse_interval(p.restrict) if p.restrict.strip() else None
    if p.pieces:
        spec = []
        for e, c in p.pieces:
            cond = parse_condition(c)
            st = S.Reals if cond == sp.true else cond.as_set()
            spec.append((parse_function(e), st, "" if cond == sp.true else sp.latex(cond)))
        return Func.build(spec, R)
    return Func.build(parse_function(p.expr), R)


def _safe(res: Result, key, fn):
    """Exécute une étude ; en cas d'échec, l'explique clairement au lieu de renvoyer un résultat douteux."""
    try:
        out = fn()
        return out
    except (Unsupported, MathInputError) as ex:
        msg = str(ex)
    except Exception as ex:  # noqa
        msg = f"{type(ex).__name__} : {ex}"
    name = dict(ORDER)[key]
    return Section(key, name, [Step(title=name, result=f"⚠️ Cette étude n'a pas pu être menée automatiquement : {msg}. "
                                    "Aucun résultat n'est affiché plutôt que d'afficher un résultat non fiable.",
                                    status="non déterminé")])


def analyze(p: Params) -> Result:
    res = Result()
    f = build_function(p)                       # lève MathInputError / Unsupported pour une saisie impossible
    res.func = f
    res.d = d = f.deriv()
    res.d2 = d2 = d.deriv()
    want = p.studies if p.studies else set(KEYS)
    pts = _numbers(p.points)
    secs = {}

    def run(key, fn):
        if key in want:
            secs[key] = _safe(res, key, fn)

    run("domaine", lambda: domain.study(f))
    run("parite", lambda: parity.study(f))
    run("limites", lambda: limits.study(f))
    run("continuite", lambda: continuity.continuity(f, sorted({*continuity.auto_continuity_points(f), *pts}, key=float)))
    run("derivabilite", lambda: continuity.derivability(f, d, sorted({*continuity.auto_derivability_points(f, d), *[q for q in pts if f.contains(q)]}, key=float)))
    run("derivees", lambda: derivatives.study(f, d, d2))
    asym_sec = _safe(res, "asymptotes", lambda: asymptotes.study(f)) if ("asymptotes" in want or "courbe" in want) else None
    if asym_sec:
        res.asym = asym_sec.data.get("asym", [])
        if "asymptotes" in want:
            secs["asymptotes"] = asym_sec
    if "position" in want:
        try:
            g_e = parse_function(p.g_expr or "x")
            res.g2 = Func.build(g_e)
            secs["position"] = _safe(res, "position", lambda: equations.position(f, g_e))
        except (MathInputError, Unsupported) as ex:
            secs["position"] = Section("position", "Position relative", [Step(title="Position relative", result=f"⚠️ {ex}", status="non déterminé")])
    run("signes", lambda: variations.sign_section(f))
    var_sec = _safe(res, "variations", lambda: variations.variations(f, d)) if want & {"variations", "courbe"} else None
    if var_sec and "variations" in want:
        secs["variations"] = var_sec
    if "tangente" in want:
        a = parse_number(p.tangent_a) if p.tangent_a.strip() else (sp.Integer(1) if f.contains(1) else (f.breaks[0] if f.breaks and f.contains(f.breaks[0]) else sp.Integer(0)))
        secs["tangente"] = _safe(res, "tangente", lambda: tangent.study(f, d, d2, a))
        res.tangent = secs["tangente"].data.get("tangent")
    conc = infl = None
    if want & {"concavite", "inflexion", "courbe"}:
        try:
            conc, infl = variations.concavity(f, d, d2)
        except Exception as ex:
            conc = Section("concavite", "Concavité", [Step(title="Concavité", result=f"⚠️ Étude impossible : {ex}", status="non déterminé")])
            infl = Section("inflexion", "Points d'inflexion", [Step(title="Points d'inflexion", result=f"⚠️ Étude impossible : {ex}", status="non déterminé")])
    if "concavite" in want:
        secs["concavite"] = conc
    if "inflexion" in want:
        secs["inflexion"] = infl
    if "equations" in want:
        ks = _numbers(p.ks)
        extra = []
        if p.rhs_g.strip():
            extra.append((parse_function(p.rhs_g), p.rhs_g))
        secs["equations"] = _safe(res, "equations", lambda: equations.solve_section(f, d, ks, extra))
    if "reciproque" in want or "courbe" in want:
        I_user = parse_interval(p.inv_interval) if p.inv_interval.strip() else None
        b_user = parse_number(p.inv_point) if p.inv_point.strip() else None
        inv_sec = _safe(res, "reciproque", lambda: inverse.study(f, d, I_user, b_user))
        res.inverse = inv_sec.data.get("inverse")
        if "reciproque" in want:
            secs["reciproque"] = inv_sec
    # points remarquables pour le graphique
    sp_pts = []
    try:
        v0 = f.val(0)
        if v0 is not None:
            sp_pts.append(dict(kind="yint", x=0.0, y=float(sp.N(v0)), label=f"Intersection avec (Oy) : (0 ; {v0})"))
        for q in f.pieces:
            if q.expr.is_number:
                continue
            r, _ = real_roots(q.expr, q.dom)
            for s in r:
                sp_pts.append(dict(kind="zero", x=float(sp.N(s)), y=0.0, label=f"Zéro de f : x = {s}"))
    except Exception:
        res.warnings.append("Les intersections avec les axes n'ont pas pu être calculées.")
    if var_sec:
        for kind, a, v in var_sec.data.get("extrema", []):
            lab = {"max": "Maximum local", "min": "Minimum local", "palier": "Tangente horizontale"}[kind]
            sp_pts.append(dict(kind=kind, x=float(sp.N(a)), y=float(sp.N(v)), label=f"{lab} : ({a} ; {v})"))
    if infl:
        for a, v, _ in infl.data.get("inflexions", []):
            sp_pts.append(dict(kind="inflexion", x=float(sp.N(a)), y=float(sp.N(v)), label=f"Point d'inflexion : ({a} ; {v})"))
    if "position" in secs:
        for a, v in secs["position"].data.get("intersections", []):
            sp_pts.append(dict(kind="inter", x=float(sp.N(a)), y=float(sp.N(v)), label=f"Intersection C_f ∩ C_g : ({a} ; {v})"))
    res.special = sp_pts
    if "courbe" in want:
        secs["courbe"] = Section("courbe", "Courbe représentative", [Step(
            title="Représentation graphique",
            rule="La courbe $C_f$ est l'ensemble des points $M(x\\ ;\\ f(x))$ pour $x\\in D_f$. On la trace à partir du tableau de variations, des asymptotes et des points remarquables.",
            result="Utilisez le graphique interactif : molette ou boutons pour zoomer, glisser pour déplacer, survol pour lire les coordonnées. "
                   "Les cases à cocher affichent ou masquent asymptotes, points remarquables, tangente, droite $y=x$ et réciproque.",
            explain="Le graphique est calculé numériquement à partir de l'expression de $f$ (les points remarquables viennent des calculs exacts ci-dessus).")])
    # ordre et numérotation du programme
    num = {k: i for i, (k, _) in enumerate(ORDER, 1)}
    for k, s in secs.items():
        s.title = f"{num[k]}. {dict(ORDER)[k]}"
    res.sections = [secs[k] for k in KEYS if k in secs]
    res.title_tex = tx(f.pieces[0].expr) if f.is_single() else "\\text{par morceaux}"
    return res
