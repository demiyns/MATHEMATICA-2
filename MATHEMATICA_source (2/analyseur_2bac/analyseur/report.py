"""Export PDF de l'analyse complète (ReportLab + Matplotlib mathtext pour les formules)."""
from __future__ import annotations
import io
import os
import re
from functools import lru_cache


def _plain(s: str) -> str:
    """Markdown/LaTeX léger -> texte lisible (Unicode)."""
    rep = [(r"\mathbb{R}", "ℝ"), (r"\infty", "∞"), (r"\cup", "∪"), (r"\cap", "∩"), (r"\neq", "≠"), (r"\geq", "≥"),
           (r"\leq", "≤"), (r"\Rightarrow", "⇒"), (r"\iff", "⇔"), (r"\in", "∈"), (r"\notin", "∉"), (r"\to", "→"),
           (r"\lim", "lim"), (r"\sqrt", "√"), (r"\ln", "ln"), (r"\pi", "π"), (r"\approx", "≈"), (r"\emptyset", "∅"),
           (r"\left", ""), (r"\right", ""), (r"\dfrac", "frac"), (r"\quad", "  "), (r"\ ", " "), (r"\,", " "), (r"\;", " "),
           (r"\cdot", "·"), (r"\mid", "|"), (r"\{", "{"), (r"\}", "}")]
    for a, b in rep:
        s = s.replace(a, b)
    s = re.sub(r"\\text\{([^}]*)\}", r"\1", s)
    s = re.sub(r"\\frac\{([^{}]*)\}\{([^{}]*)\}", r"(\1)/(\2)", s)
    s = s.replace("$", "").replace("**", "")
    s = re.sub(r"\^\{([^{}]*)\}", r"^\1", s)
    s = re.sub(r"_\{([^{}]*)\}", r"_\1", s)
    s = s.replace("\\", "")
    return s


def _esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


@lru_cache(maxsize=512)
def _formula_png(tex: str, color: str = "black"):
    """Rend une ligne LaTeX en PNG avec mathtext ; None si non supportée."""
    try:
        from matplotlib.backends.backend_agg import FigureCanvasAgg
        from matplotlib.figure import Figure
        t = tex.replace(r"\dfrac", r"\frac").replace(r"\operatorname", r"\mathrm").replace(r"\displaystyle", "")
        t = re.sub(r"\\text\{([^}]*)\}", lambda m: r"\mathrm{" + m.group(1).replace(" ", r"\ ") + "}", t)
        fig = Figure(figsize=(0.1, 0.1))          # pas de pyplot : sûr dans les threads de fond
        FigureCanvasAgg(fig)
        fig.text(0, 0, f"${t}$", fontsize=13, color=color)
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=170, bbox_inches="tight", pad_inches=0.04, transparent=True)
        return buf.getvalue()
    except Exception:
        return None


def rich(s: str) -> str:
    """Texte Markdown/LaTeX léger -> HTML simple (gras) pour les widgets Qt."""
    t = _plain(re.sub(r"\*\*(.+?)\*\*", "\x01\\1\x02", s))
    return _esc(t).replace("\x01", "<b>").replace("\x02", "</b>").replace("\n", "<br>")


def formula_png(tex: str, color: str = "black"):
    return _formula_png(tex, color)


def build_pdf(res, graph_png: bytes | None = None, title: str = "", logo_path: str | None = None) -> bytes:
    import matplotlib
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle, KeepTogether
    from reportlab.lib.utils import ImageReader
    from .tables import to_grid

    font = "Helvetica"
    ttf = os.path.join(matplotlib.get_data_path(), "fonts", "ttf", "DejaVuSans.ttf")
    ttfb = os.path.join(matplotlib.get_data_path(), "fonts", "ttf", "DejaVuSans-Bold.ttf")
    if os.path.exists(ttf):
        pdfmetrics.registerFont(TTFont("DV", ttf))
        pdfmetrics.registerFont(TTFont("DVB", ttfb if os.path.exists(ttfb) else ttf))
        pdfmetrics.registerFontFamily("DV", normal="DV", bold="DVB", italic="DV", boldItalic="DVB")
        font = "DV"
    ss = getSampleStyleSheet()
    base = ParagraphStyle("b", parent=ss["Normal"], fontName=font, fontSize=9.5, leading=13)
    h1 = ParagraphStyle("h1", parent=base, fontSize=19, leading=24, spaceAfter=6, textColor=colors.HexColor("#1f3a8a"))
    h2 = ParagraphStyle("h2", parent=base, fontSize=13, leading=17, spaceBefore=12, spaceAfter=4, textColor=colors.HexColor("#1f3a8a"))
    h3 = ParagraphStyle("h3", parent=base, fontSize=10.5, spaceBefore=6, textColor=colors.HexColor("#111"))
    note = ParagraphStyle("n", parent=base, textColor=colors.HexColor("#555"), fontSize=8.5)

    def md(s):
        s = _esc(_plain(s))
        return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)

    def mdb(s):  # conserve le gras Markdown
        t = _plain(re.sub(r"\*\*(.+?)\*\*", "\x01\\1\x02", s))
        return _esc(t).replace("\x01", "<b>").replace("\x02", "</b>")

    story = [Paragraph("Étude complète d'une fonction — 2BAC", h1)]
    story.append(Paragraph(_esc(_plain(title or "")), base))
    story.append(Paragraph("Document généré automatiquement. Les calculs sont faits avec SymPy (symbolique) puis contrôlés "
                           "numériquement ; chaque résultat indique son statut (prouvé, vérifié numériquement, approché, non déterminé).", note))
    for sec in res.sections:
        story.append(Paragraph(_esc(sec.title), h2))
        for st in sec.steps:
            blk = [Paragraph(mdb(st.title), h3)]
            if st.rule:
                blk.append(Paragraph("<b>Règle :</b> " + mdb(st.rule), base))
            for line in st.calc:
                png = _formula_png(line)
                if png:
                    iw, ih = ImageReader(io.BytesIO(png)).getSize()
                    sc = min(1.0, 15.5 * cm / (iw * 72 / 170))
                    blk.append(Image(io.BytesIO(png), width=iw * 72 / 170 * sc, height=ih * 72 / 170 * sc, hAlign="LEFT"))
                else:
                    blk.append(Paragraph("&nbsp;&nbsp;" + _esc(_plain(line)), base))
            if st.result:
                blk.append(Paragraph("<b>Résultat :</b> " + mdb(st.result), base))
            if st.explain:
                blk.append(Paragraph("<i>En français simple :</i> " + mdb(st.explain), base))
            blk.append(Paragraph(f"Statut : {_esc(st.status)}", note))
            story.append(KeepTogether(blk[:4]))
            story += blk[4:]
            story.append(Spacer(1, 3))
        for t in sec.tables:
            story.append(Paragraph(_esc(t.title), h3))
            grid = [[Paragraph(_esc(str(c)), base) for c in row] for row in to_grid(t)]
            tb = Table(grid, hAlign="LEFT")
            tb.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.8, colors.black), ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#eef3fb"))]))
            story.append(tb)
            for n in t.notes:
                story.append(Paragraph("Remarque : " + _esc(n), note))
        if sec.key == "courbe" and graph_png:
            story.append(Image(io.BytesIO(graph_png), width=16 * cm, height=11.4 * cm))
    buf = io.BytesIO()
    def deco(canvas, doc):
        canvas.saveState()
        canvas.setFont(font, 8)
        canvas.setFillColor(colors.HexColor("#1f3a8a"))
        if logo_path and os.path.exists(logo_path):
            canvas.drawImage(logo_path, 2 * cm, A4[1] - 1.45 * cm, 0.8 * cm, 0.8 * cm, mask="auto")
        canvas.drawString(2.9 * cm, A4[1] - 1.0 * cm, "MATHÉMATICA — Advanced Function Analyzer")
        canvas.setFillColor(colors.HexColor("#666666"))
        canvas.drawRightString(A4[0] - 2 * cm, 1.0 * cm, f"Page {doc.page}")
        canvas.drawString(2 * cm, 1.0 * cm, "Understand. Calculate. Visualize.")
        canvas.restoreState()

    SimpleDocTemplate(buf, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2.2 * cm, bottomMargin=1.8 * cm,
                      title="MATHÉMATICA — Étude de fonction").build(story, onFirstPage=deco, onLaterPages=deco)
    return buf.getvalue()


def graph_png_bytes(g, show=None) -> bytes:
    from .plotting import mpl_figure
    fig = mpl_figure(g, show or {})
    b = io.BytesIO()
    fig.savefig(b, format="png", dpi=140)
    return b.getvalue()
