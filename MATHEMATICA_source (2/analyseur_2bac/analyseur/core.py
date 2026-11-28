"""Noyau : fonction par morceaux, formatage, limites, racines, analyse de signe."""
from __future__ import annotations
from dataclasses import dataclass, field
import numpy as np
import sympy as sp
from sympy import oo, S, Interval, FiniteSet, Union
from sympy.calculus.util import continuous_domain
from sympy.solvers.inequalities import solve_univariate_inequality

from .parser import x, y, MathInputError

WINDOW = 20.0  # fenêtre de recherche numérique des racines (quand SymPy ne sait pas résoudre)


class Unsupported(Exception):
    """Situation que le programme ne sait pas traiter de façon fiable."""


# ----------------------------------------------------------------- structures de résultat
@dataclass
class Step:
    """Un bloc de rédaction : règle -> calcul -> résultat -> explication."""
    title: str
    rule: str = ""
    calc: list = field(default_factory=list)      # lignes LaTeX (une formule par ligne)
    result: str = ""                              # Markdown, formules entre $...$
    explain: str = ""                             # français simple
    status: str = "prouvé"                        # prouvé | vérifié numériquement | approché | non déterminé


@dataclass
class Section:
    key: str
    title: str
    steps: list = field(default_factory=list)
    tables: list = field(default_factory=list)
    data: dict = field(default_factory=dict)


# ----------------------------------------------------------------- formatage
def tx(v) -> str:
    """LaTeX d'une valeur."""
    v = sp.sympify(v)
    if v == oo:
        return r"+\infty"
    if v == -oo:
        return r"-\infty"
    if v.is_Float:
        return approx(v)
    return sp.latex(v, ln_notation=True, inv_trig_style="full")


def ut(v) -> str:
    """Texte brut (unicode) d'une valeur."""
    import re
    v = sp.sympify(v)
    if v == oo:
        return "+∞"
    if v == -oo:
        return "-∞"
    if v.is_Float:
        return approx(v)
    s = sp.sstr(v)
    for a, b in (("**", "^"), ("sqrt", "√"), ("log", "ln"), ("exp(", "e^("), ("pi", "π"), ("*", "·")):
        s = s.replace(a, b)
    return re.sub(r"\bE\b", "e", s)


def approx(v, nd=6) -> str:
    try:
        f = float(v)
    except Exception:
        return str(v)
    if f in (float("inf"), float("-inf")):
        return "+∞" if f > 0 else "-∞"
    return f"{f:.{nd}g}"


def ptval(f, s) -> str:
    """Ordonnée f(s) en LaTeX ; pour une abscisse approchée, valeur arrondie."""
    if s.is_Float:
        v = f.nval(s)
        return "?" if v is None else ("0" if abs(v) < 1e-9 else approx(v))
    v = f.val(s)
    return "?" if v is None else tx(v)


def fnum(v) -> float:
    return float(sp.N(v)) if v not in (oo, -oo) else (float("inf") if v == oo else float("-inf"))


def sgn_char(v, tol=1e-14):
    if v is None:
        return ""
    return "+" if v > tol else "-" if v < -tol else "0"


def components(dom) -> list:
    """Liste triée des intervalles qui composent un ensemble (sinon Unsupported)."""
    if dom == S.EmptySet:
        return []
    if isinstance(dom, Interval):
        return [dom]
    if isinstance(dom, Union) and all(isinstance(a, Interval) for a in dom.args):
        return sorted(dom.args, key=lambda I: fnum(I.start))
    raise Unsupported("Le domaine n'est pas une réunion finie d'intervalles (points isolés ou famille "
                      "infinie d'exclusions, par exemple tan x). Utilisez « intervalle d'étude », "
                      "par exemple [0 ; π].")


def fmt_interval(I, tex=False) -> str:
    a, b = I.start, I.end
    lb = "[" if (not I.left_open and a.is_finite) else "]"
    rb = "]" if (not I.right_open and b.is_finite) else "["
    f = tx if tex else ut
    return f"{lb}{f(a)} ; {f(b)}{rb}"


def fmt_set(dom, tex=False) -> str:
    if dom == S.EmptySet:
        return r"\emptyset" if tex else "∅"
    if dom == S.Reals:
        return r"\mathbb{R}" if tex else "ℝ"
    if isinstance(dom, FiniteSet):
        inner = ", ".join((tx if tex else ut)(a) for a in sorted(dom.args, key=fnum))
        return "\\{" + inner + "\\}" if tex else "{" + inner + "}"
    try:
        cs = components(dom)
    except Unsupported:
        return sp.latex(dom) if tex else str(dom)
    return (r" \cup " if tex else " ∪ ").join(fmt_interval(I, tex) for I in cs)


def probe_between(a, b):
    a, b = sp.sympify(a), sp.sympify(b)
    if a == -oo and b == oo:
        return S.Zero
    if a == -oo:
        return b - 1
    if b == oo:
        return a + 1
    return (a + b) / 2


def sorted_unique(pts, tol=1e-12) -> list:
    out = []
    for p in sorted(pts, key=fnum):
        if out and abs(fnum(p) - fnum(out[-1])) <= tol * (1 + abs(fnum(p))) and p.is_finite:
            continue
        if out and p == out[-1]:
            continue
        out.append(p)
    return out


def clean(e):
    """Simplifie/factorise sans introduire de valeur absolue."""
    try:
        s = sp.factor(sp.simplify(e))
    except Exception:
        return e
    if s.has(sp.Abs) and not e.has(sp.Abs):
        return e
    return s


# ----------------------------------------------------------------- racines / signes
def real_roots(expr, dom, window=WINDOW):
    """Racines réelles de expr dans dom -> (liste triée, exact). Lève Unsupported si expr == 0."""
    if dom == S.EmptySet:
        return [], True
    if sp.simplify(expr) == 0:
        raise Unsupported("expression identiquement nulle")
    try:
        sol = sp.solveset(expr, x, dom)
    except Exception:
        sol = None
    if isinstance(sol, FiniteSet):
        return sorted_unique([s for s in sol if s.is_real is not False]), True
    if sol == S.EmptySet:
        return [], True
    # repli numérique (balayage + brentq) : le résultat est approché
    from scipy.optimize import brentq
    f = sp.lambdify(x, expr, "numpy")
    roots = []
    for I in components(dom.intersect(Interval(-window, window))):
        a, b = fnum(I.start), fnum(I.end)
        xs = np.linspace(a, b, 4001)[1:-1]
        with np.errstate(all="ignore"):
            vs = np.array(f(xs), dtype=float)
        for i in range(len(xs) - 1):
            v1, v2 = vs[i], vs[i + 1]
            if np.isfinite(v1) and np.isfinite(v2) and v1 * v2 < 0 and abs(v1) < 1e6 and abs(v2) < 1e6:
                try:
                    roots.append(sp.Float(brentq(lambda t: float(f(t)), xs[i], xs[i + 1], xtol=1e-14), 15))
                except Exception:
                    pass
            elif np.isfinite(v1) and v1 == 0:
                roots.append(sp.Float(xs[i], 15))
    return sorted_unique(roots), False


@dataclass
class Piece:
    expr: sp.Expr
    dom: sp.Set
    label: str = ""          # condition affichée (LaTeX)
    cond: object = None      # ensemble défini par la condition du morceau (avant restriction au domaine naturel)


def _split_abs(expr, dom):
    """Remplace les |u| par u ou -u sur les ensembles où u>=0 / u<0."""
    bars = [n for n in sp.preorder_traversal(expr) if isinstance(n, sp.Abs)]
    if not bars:
        return [(expr, dom)]
    a = next(n for n in bars if not n.args[0].has(sp.Abs))
    u = a.args[0]
    out = []
    try:
        pos = solve_univariate_inequality(u >= 0, x, relational=False, domain=dom)
    except Exception:
        raise Unsupported("Impossible de résoudre le signe de l'expression dans la valeur absolue "
                          f"|{sp.sstr(u)}|. Précisez un intervalle d'étude.")
    neg = dom.intersect(S.Reals - pos) if pos != dom else S.EmptySet
    for sub, st in ((u, dom.intersect(pos)), (-u, neg)):
        if st != S.EmptySet:
            out += _split_abs(expr.xreplace({a: sub}), st)
    return out


def natural_domain(e, st=S.Reals):
    """Domaine de e dans l'ensemble st. Gère les exclusions périodiques (tan x, 1/sin x)
    à condition que st soit borné (intervalle d'étude)."""
    try:
        nd = continuous_domain(e, x, S.Reals)
    except Exception as ex:
        raise Unsupported(f"Domaine de {sp.sstr(e)} non déterminé par SymPy ({type(ex).__name__}).")
    imgs = list(nd.atoms(sp.ImageSet))
    if not imgs:
        return st.intersect(nd)
    lo, hi = st.inf, st.sup
    if not (lo.is_finite and hi.is_finite):
        raise Unsupported("Cette fonction a une infinité de valeurs interdites (périodiques) : "
                          "précisez un intervalle d'étude borné, par exemple [0 ; π].")
    pts = []
    for im in imgs:
        lam = im.lamda
        n = lam.variables[0]
        if im.base_sets != (S.Integers,) or not isinstance(lam.expr, sp.Expr):
            raise Unsupported("Domaine périodique trop complexe pour cette version.")
        a_, b_ = sp.diff(lam.expr, n), lam.expr.subs(n, 0)
        if a_ == 0 or a_.has(n):
            raise Unsupported("Domaine périodique non linéaire en n.")
        k1, k2 = sorted([fnum((lo - b_) / a_), fnum((hi - b_) / a_)])
        import math
        for k in range(math.floor(k1) - 1, math.ceil(k2) + 2):
            pt = sp.simplify(lam.expr.subs(n, k))
            if fnum(lo) - 1e-12 <= fnum(pt) <= fnum(hi) + 1e-12:
                pts.append(pt)
    nd0 = nd.xreplace({im: S.EmptySet for im in imgs})
    return st.intersect(nd0) - FiniteSet(*pts)


# ----------------------------------------------------------------- fonction par morceaux
class Func:
    """f définie par morceaux : liste de Piece(expr, dom) à domaines disjoints."""

    def __init__(self, pieces):
        self.pieces = list(pieces)
        self._lim = {}
        self.domain = Union(*[p.dom for p in self.pieces]) if self.pieces else S.EmptySet
        self.comps = components(self.domain)
        self.breaks = self._breaks()

    # -- construction
    @classmethod
    def build(cls, spec, restrict=None):
        """spec : expression SymPy, ou liste de (expression, ensemble, étiquette_latex)."""
        R = restrict if restrict is not None else S.Reals
        items = []
        if isinstance(spec, sp.Expr):
            items = [(spec, R, "")]
        else:
            remaining = R
            for e, st, lab in spec:
                items.append((e, remaining.intersect(st), lab))
                remaining = remaining - st
        pieces = []
        for e, st, lab in items:
            for e2, st2 in _split_abs(e, st):
                dom = natural_domain(e2, st2)
                if dom != S.EmptySet:
                    pieces.append(Piece(e2, dom, lab, st2))
        if not pieces:
            raise Unsupported("Le domaine de définition est vide.")
        return cls(pieces)

    def _breaks(self):
        pts = set()
        for p in self.pieces:
            for I in components(p.dom):
                for e in (I.start, I.end):
                    if e.is_finite:
                        pts.add(e)
        return sorted_unique(list(pts))

    def contains(self, a) -> bool:
        return bool(self.domain.contains(sp.sympify(a)))

    def piece_at(self, a):
        a = sp.sympify(a)
        for p in self.pieces:
            if bool(p.dom.contains(a)):
                return p
        return None

    def side_piece(self, a, side):
        a = sp.sympify(a)
        B = self.breaks
        if side == "+":
            nxt = next((b for b in B if fnum(b) > fnum(a) + 1e-15), oo) if a != oo else oo
            probe = probe_between(a, nxt)
        else:
            prv = next((b for b in reversed(B) if fnum(b) < fnum(a) - 1e-15), -oo) if a != -oo else -oo
            probe = probe_between(prv, a)
        return self.piece_at(probe)

    # -- valeurs
    def val(self, a):
        p = self.piece_at(a)
        if p is None:
            return None
        v = p.expr.subs(x, a)
        if v.has(sp.zoo, sp.nan, oo, -oo):
            return None
        return sp.simplify(v)

    def nval(self, a):
        p = self.piece_at(a)
        if p is None:
            return None
        try:
            v = sp.N(p.expr.subs(x, a), 30)
            if v.is_real and v.is_finite:
                return float(v)
        except Exception:
            pass
        return None

    def limit(self, a, side="+"):
        """Limite en a (fini ou ±oo) du côté side. None : non définie / non déterminée."""
        a = sp.sympify(a)
        if a == oo:
            side = "-"
        if a == -oo:
            side = "+"
        key = (a, side)
        if key in self._lim:
            return self._lim[key]
        res = None
        p = self.side_piece(a, side)
        if p is not None:
            try:
                L = sp.limit(p.expr, x, a, side)
                if not (isinstance(L, sp.AccumBounds) or L.has(sp.Limit, sp.AccumBounds) or L in (sp.nan, sp.zoo)):
                    res = sp.simplify(L)
            except Exception:
                res = None
        self._lim[key] = res
        return res

    def check_limit(self, a, side, L):
        """Contrôle numérique d'une limite : True / False / None (impossible)."""
        p = self.side_piece(a, side if a not in (oo, -oo) else ("-" if a == oo else "+"))
        if p is None or L is None:
            return None
        import mpmath as mp
        mp.mp.dps = 50
        f = sp.lambdify(x, p.expr, "mpmath")
        try:
            if a == oo:
                pts = [mp.mpf(10) ** 4, mp.mpf(10) ** 8]
            elif a == -oo:
                pts = [-mp.mpf(10) ** 4, -mp.mpf(10) ** 8]
            else:
                s = 1 if side == "+" else -1
                A = mp.mpf(sp.N(a, 50))
                pts = [A + s * mp.mpf(10) ** -4, A + s * mp.mpf(10) ** -8]
            v1, v2 = [mp.re(f(t)) for t in pts]
            if L in (oo, -oo):
                sgn = 1 if L == oo else -1
                return bool(sgn * v2 > 5 and sgn * v2 > sgn * v1)
            Lf = mp.mpf(sp.N(L, 50))
            return bool(abs(v2 - Lf) <= abs(v1 - Lf) * 1.0001 + mp.mpf(10) ** -12 and abs(v2 - Lf) < 0.1)
        except Exception:
            return None

    # -- dérivation et combinaisons
    def deriv(self):
        ps = []
        for p in self.pieces:
            d_raw = sp.diff(p.expr, x)
            inter = p.dom.interior
            try:
                dom = natural_domain(d_raw, inter)
            except Unsupported:
                dom = inter
            if dom != S.EmptySet:
                ps.append(Piece(clean(d_raw), dom, p.label, p.cond))
        return Func(ps)

    def combine(self, other, op):
        """op(f, g) sur l'intersection des domaines ; other : Func ou expression."""
        if not isinstance(other, Func):
            other = Func.build(sp.sympify(other))
        ps = []
        for p in self.pieces:
            for q in other.pieces:
                dom = p.dom.intersect(q.dom)
                if dom != S.EmptySet:
                    ps.append(Piece(op(p.expr, q.expr), dom, p.label, dom))
        if not ps:
            raise Unsupported("Les deux fonctions n'ont aucun point commun dans leur domaine.")
        return Func(ps)

    def display_cases(self):
        return [(p.expr, p.label or fmt_set(p.dom, tex=True)) for p in self.pieces]

    def is_single(self):
        return len(self.pieces) == 1


# ----------------------------------------------------------------- étude de signe générique
def scan(h: Func, base: Func, extra=()):
    """Étudie le signe de h sur le domaine de `base`.
    Retourne keys (points critiques triés), signs (par intervalle '+','-','0' ou '' hors domaine),
    marks ('0' si h s'annule, '‖' si h non définie) et exact (racines exactes ?)."""
    pts = [S.NegativeInfinity if False else -oo, oo]
    for I in base.comps + h.comps:
        pts += [I.start, I.end]
    pts += list(base.breaks) + list(extra)
    exact = True
    for p in h.pieces:
        if p.expr.is_number:
            continue
        r, ex = real_roots(p.expr, p.dom)
        exact &= ex
        pts += r
    # on ne garde que les points dans l'adhérence du domaine de base
    lo, hi = base.comps[0].start, base.comps[-1].end
    keys = sorted_unique([p for p in pts if fnum(lo) <= fnum(p) <= fnum(hi)])
    signs = []
    for a, b in zip(keys[:-1], keys[1:]):
        m = probe_between(a, b)
        signs.append(sgn_char(h.nval(m)) if base.contains(m) else "")
    marks = []
    for k in keys:
        if k in (oo, -oo):
            marks.append("")
        elif h.contains(k):
            v = h.nval(k)
            marks.append("0" if v is not None and abs(v) < 1e-14 else "")
        else:
            marks.append("‖")
    return keys, signs, marks, exact


def _solve_worker(eq, q):
    try:
        q.put([sp.srepr(r) for r in sp.solve(eq, x)])
    except Exception:
        q.put(None)


def solve_with_timeout(eq, timeout=8.0):
    """sp.solve(eq, x) avec limite de temps (processus séparé si possible). Liste vide si trop long."""
    import multiprocessing as mp
    import threading
    try:
        ctx = mp.get_context("fork")
        q = ctx.Queue()
        pr = ctx.Process(target=_solve_worker, args=(eq, q), daemon=True)
        pr.start()
        pr.join(timeout)
        if pr.is_alive():
            pr.terminate()
            return []
        out = q.get(timeout=1) if not q.empty() else None
        return [sp.sympify(r) for r in out] if out else []
    except ValueError:      # pas de fork (Windows) : thread avec délai
        box = []
        t = threading.Thread(target=lambda: box.append(sp.solve(eq, x)), daemon=True)
        t.start(); t.join(timeout)
        return box[0] if box else []
