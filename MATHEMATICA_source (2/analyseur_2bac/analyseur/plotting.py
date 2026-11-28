"""O. Courbe représentative : échantillonnage (NumPy) + figures Plotly (interface) et Matplotlib (PDF)."""
from __future__ import annotations
import numpy as np
import sympy as sp
from sympy import oo
from .parser import x
from .core import Func, components, fnum, Unsupported

YCLIP = 1e4


def sample_func(f: Func, lo: float, hi: float, n: int = 3000):
    """Liste de segments (xs, ys) : un par intervalle du domaine, sans relier les branches séparées."""
    segs = []
    for p in f.pieces:
        fn = sp.lambdify(x, p.expr, "numpy")
        for I in components(p.dom):
            a, b = max(fnum(I.start), lo), min(fnum(I.end), hi)
            if a >= b:
                continue
            w = b - a
            near = w * np.geomspace(1e-9, 1e-2, 30)
            xs = np.unique(np.concatenate([np.linspace(a, b, n), a + near, b - near]))
            if I.left_open and fnum(I.start) >= lo:
                xs = xs[xs > a]
            if I.right_open and fnum(I.end) <= hi:
                xs = xs[xs < b]
            with np.errstate(all="ignore"):
                ys = np.asarray(fn(xs.astype(complex)), dtype=complex)
            ys = np.where(np.abs(ys.imag) < 1e-9, ys.real, np.nan)
            ys[np.abs(ys) > YCLIP] = np.nan
            segs.append((xs, ys.astype(float)))
    return segs


def sample_inverse(f: Func, I, lo, hi, n=3000):
    """Courbe de f^-1 par symétrie : on trace (f(t), t) pour t dans I."""
    segs = []
    for xs, ys in sample_func(Func(_restrict(f, I)), -1e4, 1e4, n):
        segs.append((ys, xs))
    return segs


def _restrict(f, I):
    from .core import Piece
    out = []
    for p in f.pieces:
        dom = p.dom.intersect(I)
        if dom != sp.S.EmptySet:
            out.append(Piece(p.expr, dom, p.label, p.cond))
    return out


def auto_yrange(segs, lo, hi, default=(-10, 10)):
    ys = np.concatenate([s[1][(s[0] >= lo) & (s[0] <= hi)] for s in segs]) if segs else np.array([])
    ys = ys[np.isfinite(ys)]
    if ys.size == 0:
        return default
    a, b = np.percentile(ys, [3, 97])
    m = max((b - a) * 0.25, 1.0)
    return float(max(a - m, -200)), float(min(b + m, 200))


def build_graph(res, lo=-6.0, hi=6.0):
    """Rassemble toutes les données nécessaires au tracé (indépendant de Plotly/Matplotlib)."""
    f = res.func
    span = hi - lo
    g = dict(lo=lo, hi=hi, f=sample_func(f, lo - span, hi + span), asym=res.asym, special=res.special,
             tangent=res.tangent, g2=None, inv=None)
    g["ylim"] = auto_yrange(g["f"], lo, hi)
    if res.g2 is not None:
        g["g2"] = sample_func(res.g2, lo - span, hi + span)
    if res.inverse:
        g["inv"] = sample_inverse(f, res.inverse["I"], lo, hi)
    return g


def _line(m, p, lo, hi):
    return np.array([lo, hi]), np.array([m * lo + p, m * hi + p], dtype=float)


def _decor(g, show):
    """Liste neutre d'éléments à dessiner : ('line', xs, ys, label, style) ..."""
    lo, hi = g["lo"], g["hi"]
    ylo, yhi = g["ylim"]
    items = []
    if show.get("asym", True):
        for a in g["asym"]:
            t = a["type"]
            if t == "V":
                items.append(("line", [fnum(a["x"])] * 2, [ylo, yhi], f"x = {a['x']}", "asym"))
            elif t == "H":
                items.append(("line", [lo, hi], [fnum(a["y"])] * 2, f"y = {a['y']}", "asym"))
            elif t == "O":
                xs, ys = _line(fnum(a["m"]), fnum(a["p"]), lo, hi)
                items.append(("line", list(xs), list(ys), f"y = {sp.expand(a['m'] * x + a['p'])}", "asym"))
    t = g["tangent"]
    if show.get("tangent", True) and t:
        if t["type"] == "line":
            xs, ys = _line(fnum(t["m"]), fnum(t["p"]), lo, hi)
            items.append(("line", list(xs), list(ys), f"T : y = {sp.expand(t['m'] * x + t['p'])}", "tangent"))
        elif t["type"] == "vertical":
            items.append(("line", [fnum(t["a"])] * 2, [ylo, yhi], f"T : x = {t['a']}", "tangent"))
        elif t["type"] == "halves":
            for h in t["halves"]:
                a = fnum(t["a"])
                xs = (a - 2, a) if h["side"] == "gauche" else (a, a + 2)
                items.append(("line", list(xs), [fnum(h["m"]) * u + fnum(h["p"]) for u in xs], f"demi-tangente {h['side']}", "tangent"))
    if show.get("yx", False):
        items.append(("line", [lo, hi], [lo, hi], "y = x", "diag"))
    for pt in g["special"]:
        if show.get(pt["kind"], True) and np.isfinite(pt["x"]) and np.isfinite(pt["y"]):
            items.append(("pt", pt["x"], pt["y"], pt["label"], pt["kind"]))
    return items


def plotly_figure(g, show):
    import plotly.graph_objects as go
    fig = go.Figure()
    for i, (xs, ys) in enumerate(g["f"]):
        fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", name="C_f", legendgroup="f", showlegend=(i == 0),
                                 line=dict(color="#1f5fbf", width=2.5), hovertemplate="x=%{x:.5g}<br>y=%{y:.5g}<extra>C_f</extra>"))
    if show.get("g2", True) and g["g2"]:
        for i, (xs, ys) in enumerate(g["g2"]):
            fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", name="C_g", legendgroup="g", showlegend=(i == 0),
                                     line=dict(color="#2e9e5b", width=2.5)))
    if show.get("inv", True) and g["inv"]:
        for i, (xs, ys) in enumerate(g["inv"]):
            fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", name="C_f⁻¹", legendgroup="inv", showlegend=(i == 0),
                                     line=dict(color="#c0392b", width=2.5)))
    colors = dict(asym="#7f8c8d", tangent="#e67e22", diag="#8e44ad")
    pcol = dict(zero="#000", yint="#000", max="#c0392b", min="#2980b9", inflexion="#16a085", palier="#7f8c8d", inter="#8e44ad")
    for it in _decor(g, show):
        if it[0] == "line":
            fig.add_trace(go.Scatter(x=it[1], y=it[2], mode="lines", name=it[3],
                                     line=dict(color=colors[it[4]], width=1.6, dash="dash")))
        else:
            fig.add_trace(go.Scatter(x=[it[1]], y=[it[2]], mode="markers", name=it[3], showlegend=False,
                                     marker=dict(size=9, color=pcol.get(it[4], "#000"), line=dict(width=1, color="white")),
                                     hovertemplate=f"{it[3]}<br>({it[1]:.5g} ; {it[2]:.5g})<extra></extra>"))
    fig.update_layout(height=620, margin=dict(l=10, r=10, t=30, b=10), hovermode="closest", plot_bgcolor="white",
                      xaxis=dict(range=[g["lo"], g["hi"]], zeroline=True, zerolinewidth=2, zerolinecolor="#222", gridcolor="#e5e5e5", title="x"),
                      yaxis=dict(range=list(g["ylim"]), zeroline=True, zerolinewidth=2, zerolinecolor="#222", gridcolor="#e5e5e5", title="y",
                                 scaleanchor="x" if show.get("ortho", False) else None),
                      legend=dict(orientation="h", y=-0.12))
    return fig


def draw_axes(ax, g, show, dark=False):
    """Dessine tout sur un axe Matplotlib (utilisé par le PDF et par l'application de bureau)."""
    fg = "#e8eefc" if dark else "black"
    cf = "#5aa9ff" if dark else "#1f5fbf"
    for xs, ys in g["f"]:
        ax.plot(xs, ys, color=cf, lw=2.2, label="$C_f$")
    if show.get("g2", True) and g["g2"]:
        for xs, ys in g["g2"]:
            ax.plot(xs, ys, color="#35d08a" if dark else "#2e9e5b", lw=2, label="$C_g$")
    if show.get("inv", True) and g["inv"]:
        for xs, ys in g["inv"]:
            ax.plot(xs, ys, color="#ff6b81" if dark else "#c0392b", lw=2, label="$C_{f^{-1}}$")
    for it in _decor(g, show):
        if it[0] == "line":
            ax.plot(it[1], it[2], "--", lw=1.2, color={"asym": "#9aa7c7", "tangent": "#ffb454", "diag": "#b48cff"}[it[4]])
        else:
            ax.plot([it[1]], [it[2]], "o", ms=6, color="#ffd166" if dark else "black")
    ax.axhline(0, color=fg, lw=1); ax.axvline(0, color=fg, lw=1)
    ax.set_xlim(g["lo"], g["hi"]); ax.set_ylim(*g["ylim"]); ax.grid(alpha=.25)
    h, l = ax.get_legend_handles_labels()
    uniq = dict(zip(l, h))
    if uniq:
        ax.legend(uniq.values(), uniq.keys(), loc="best", fontsize=8)


def mpl_figure(g, show):
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure
    fig = Figure(figsize=(7, 5))
    FigureCanvasAgg(fig)
    ax = fig.add_subplot(111)
    draw_axes(ax, g, show)
    fig.tight_layout()
    return fig
