"""Interface Streamlit — Analyseur de fonctions 2BAC.  Lancer :  streamlit run app.py"""
import streamlit as st

from analyseur.analyzer import ORDER, Params, analyze
from analyseur.core import Unsupported
from analyseur.parser import MathInputError
from analyseur.plotting import build_graph, plotly_figure
from analyseur.report import build_pdf, graph_png_bytes
from analyseur.tables import to_html

st.set_page_config(page_title="Analyseur de fonctions — 2BAC", page_icon="📐", layout="wide")

EXEMPLES = {
    "— choisir un exemple —": None,
    "Polynôme : x^3 - 3x + 1": dict(expr="x^3-3x+1"),
    "Rationnelle : (x^2+1)/(x-1)": dict(expr="(x^2+1)/(x-1)"),
    "Radicale : sqrt(x^2-1)": dict(expr="sqrt(x^2-1)"),
    "Logarithme : ln(x)/x": dict(expr="ln(x)/x"),
    "Exponentielle : x*e^(-x)": dict(expr="x*e^(-x)"),
    "Valeur absolue : |x^2-1|": dict(expr="|x^2-1|"),
    "Trigonométrique : sin(x)+cos(x) sur [0 ; 2π]": dict(expr="sin(x)+cos(x)", restrict="[0 ; 2*pi]"),
    "Par morceaux : x^2 si x<1 ; 2x-1 si x>=1": dict(pieces="x^2 ; x<1\n2x-1 ; x>=1"),
}


def load_example():
    ex = EXEMPLES.get(st.session_state.get("ex"))
    if ex:
        st.session_state["expr"] = ex.get("expr", "")
        st.session_state["restrict"] = ex.get("restrict", "")
        st.session_state["pieces_txt"] = ex.get("pieces", "")
        st.session_state["is_pw"] = "pieces" in ex


def render_step(s):
    st.markdown(f"##### {s.title}")
    if s.rule:
        st.info("**Règle / théorème :** " + s.rule)
    for line in s.calc:
        try:
            st.latex(line)
        except Exception:
            st.code(line)
    if s.result:
        (st.warning if s.status.startswith(("non", "à ")) else st.success)("**Résultat :** " + s.result)
    if s.explain:
        st.caption("💬 En français simple : " + s.explain)
    st.caption(f"Statut : {s.status}")


def read_params():
    pieces = None
    if st.session_state.get("is_pw"):
        pieces = []
        for ln in st.session_state.get("pieces_txt", "").splitlines():
            if ln.strip():
                e, _, c = ln.partition(";")
                pieces.append((e.strip(), c.strip()))
    s = st.session_state
    return Params(expr=s.get("expr", ""), pieces=pieces, restrict=s.get("restrict", ""), points=s.get("points", ""),
                  tangent_a=s.get("tangent_a", ""), g_expr=s.get("g_expr", "x") or "x", ks=s.get("ks", ""),
                  rhs_g=s.get("rhs_g", ""), inv_interval=s.get("inv_interval", ""), inv_point=s.get("inv_point", ""),
                  studies={k for k, n in ORDER if n in (s.get("studies") or [m for _, m in ORDER])})


st.session_state.setdefault("g_expr", "x")
st.title("📐 Analyseur de fonctions — 2BAC")
st.caption("Étude complète d'une fonction f(x) comme en examen : chaque résultat est justifié (règle → calcul → résultat → explication).")

with st.container(border=True):
    st.selectbox("Exemples", list(EXEMPLES), key="ex", on_change=load_example)
    st.checkbox("Fonction définie par morceaux", key="is_pw")
    if st.session_state.get("is_pw"):
        st.text_area("Un morceau par ligne, au format  expression ; condition   (dernier morceau : « sinon »)",
                     key="pieces_txt", height=110, placeholder="x^2 ; x<1\n2x-1 ; x>=1")
    else:
        st.text_input("f(x) =", key="expr", placeholder="ex. (x^2+1)/(x-1)  ·  sqrt(x^2-1)  ·  ln(x)/x  ·  |x-1|+e^x")
    st.text_input("Intervalle d'étude (facultatif, indispensable pour tan x ou 1/sin x)", key="restrict", placeholder="[0 ; pi]")
    with st.expander("Options des études (points, tangente, équations, comparaison, réciproque)"):
        c1, c2, c3 = st.columns(3)
        c1.text_input("Points à étudier (continuité / dérivabilité)", key="points", placeholder="0, 1")
        c1.text_input("Abscisse a de la tangente", key="tangent_a", placeholder="1")
        c2.text_input("Fonction g(x) pour la position relative", key="g_expr")
        c2.text_input("Valeurs k pour f(x)=k", key="ks", placeholder="2, -1")
        c2.text_input("g(x) pour f(x)=g(x)", key="rhs_g", placeholder="x+1")
        c3.text_input("Intervalle I pour la réciproque", key="inv_interval", placeholder="[1 ; +oo[")
        c3.text_input("Point b pour (f⁻¹)'(b)", key="inv_point", placeholder="2")
        st.multiselect("Études à effectuer", [n for _, n in ORDER], default=[n for _, n in ORDER], key="studies")
        st.caption("Syntaxe : ^ puissance, sqrt(), ln(), exp() ou e^x, |u| valeur absolue, pi, +oo / -oo. « log » est lu comme ln.")
    go = st.button("Analyser la fonction", type="primary")

if go:
    try:
        with st.spinner("Analyse en cours…"):
            st.session_state["res"] = analyze(read_params())
            st.session_state.pop("pdf", None)
    except (MathInputError, Unsupported) as e:
        st.session_state.pop("res", None)
        st.error(f"Saisie non prise en charge : {e}")
    except Exception as e:  # noqa
        st.session_state.pop("res", None)
        st.error(f"Erreur inattendue ({type(e).__name__}) : {e}")

res = st.session_state.get("res")


def graph_controls(res):
    c1, c2 = st.columns(2)
    lo = c1.number_input("x min", value=-6.0, key="xmin")
    hi = c2.number_input("x max", value=6.0, key="xmax")
    t = st.columns(5)
    show = dict(
        asym=t[0].checkbox("Asymptotes", True), tangent=t[1].checkbox("Tangente", True),
        yx=t[2].checkbox("Droite y = x", False), inv=t[3].checkbox("Réciproque", bool(res.inverse)),
        g2=t[4].checkbox("Comparer avec g", False))
    t2 = st.columns(6)
    for i, (k, lab) in enumerate([("zero", "Zéros"), ("yint", "Axe (Oy)"), ("max", "Maximums"), ("min", "Minimums"),
                                  ("inflexion", "Inflexions"), ("inter", "Intersections f/g")]):
        show[k] = t2[i].checkbox(lab, True)
    show["ortho"] = st.checkbox("Repère orthonormé", False)
    return float(lo), float(hi), show


if res is not None:
    st.subheader("Résultats")
    st.caption(f"Domaine : {res.func.domain}")
    for i, sec in enumerate(res.sections):
        with st.expander(sec.title, expanded=(i == 0)):
            for s in sec.steps:
                render_step(s)
                st.divider()
            for t in sec.tables:
                st.markdown(f"**{t.title}**")
                st.markdown(to_html(t), unsafe_allow_html=True)
                for n in t.notes:
                    st.caption("Remarque : " + n)
            if sec.key == "courbe":
                lo, hi, show = graph_controls(res)
                g = build_graph(res, lo, hi)
                fig = plotly_figure(g, show)
                st.plotly_chart(fig, use_container_width=True, config=dict(scrollZoom=True, displaylogo=False))
                st.session_state["graph_cfg"] = (g, show)
    st.divider()
    if st.button("📄 Préparer l'export PDF de l'analyse complète"):
        with st.spinner("Création du PDF…"):
            g = build_graph(res, -6, 6)
            png = graph_png_bytes(g, dict(asym=True, tangent=True, inv=bool(res.inverse), g2=False, zero=True, yint=True, max=True, min=True, inflexion=True))
            st.session_state["pdf"] = build_pdf(res, png, f"Fonction étudiée : f(x) = {st.session_state.get('expr', '(par morceaux)')}")
    if st.session_state.get("pdf"):
        st.download_button("⬇️ Télécharger le PDF", st.session_state["pdf"], file_name="analyse_fonction.pdf", mime="application/pdf")
else:
    st.info("Saisissez une fonction puis cliquez sur « Analyser la fonction ». Un aperçu de la courbe s'affichera ici.")
    try:
        from analyseur.analyzer import build_function
        from analyseur.plotting import sample_func
        import numpy as np
        p = read_params()
        if p.expr.strip() or p.pieces:
            f = build_function(p)
            import plotly.graph_objects as go
            fig = go.Figure()
            for xs, ys in sample_func(f, -8, 8):
                fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color="#1f5fbf", width=2.5), showlegend=False))
            fig.update_layout(height=380, margin=dict(l=5, r=5, t=10, b=5), yaxis=dict(range=[-10, 10]), plot_bgcolor="white")
            st.plotly_chart(fig, use_container_width=True)
    except Exception:
        pass
