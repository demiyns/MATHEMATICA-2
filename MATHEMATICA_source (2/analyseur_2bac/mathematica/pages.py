"""Pages de l'application : Accueil, Analyseur, Graphiques, Enregistrées, Historique, Exemples, Paramètres, À propos."""
from __future__ import annotations
import numpy as np

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDoubleSpinBox, QFileDialog, QFormLayout, QGridLayout, QHBoxLayout,
                               QInputDialog, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMessageBox, QPlainTextEdit,
                               QPushButton, QScrollArea, QVBoxLayout, QWidget)
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg, NavigationToolbar2QT
from matplotlib.figure import Figure

from analyseur.analyzer import ORDER, Params
from analyseur.core import Func, Unsupported, tx
from analyseur.parser import MathInputError, parse_function
from analyseur.plotting import build_graph, draw_axes
from .examples import EXAMPLES
from .storage import Store, label_of, params_from_dict
from .theme import palette
from .widgets import CollapsibleSection, FormulaLabel, StepWidget, VariationTable, card, text_label
from . import APP_NAME, APP_SUBTITLE, APP_TAGLINE, APP_VERSION

GLYPH = dict(domaine="∈", parite="±", limites="→", continuite="∿", derivabilite="′", derivees="f″", asymptotes="⟋",
             position="⇅", signes="±", variations="↗", tangente="⟍", concavite="∪", inflexion="◎", equations="=",
             reciproque="f⁻¹", courbe="📈")


def scrolled(widget: QWidget) -> QScrollArea:
    s = QScrollArea(); s.setWidgetResizable(True); s.setWidget(widget); s.setFrameShape(QScrollArea.Shape.NoFrame)
    widget.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
    s.viewport().setAutoFillBackground(False)
    return s


def title_block(title, sub=""):
    box = QVBoxLayout(); box.setSpacing(2)
    t = QLabel(title); t.setObjectName("h2"); box.addWidget(t)
    if sub:
        s = QLabel(sub); s.setObjectName("muted"); box.addWidget(s)
    return box


# ============================================================================ ACCUEIL
class HomePage(QWidget):
    analyze_requested = Signal(object)

    def __init__(self, store: Store):
        super().__init__()
        self.store = store
        inner = QWidget(); lay = QVBoxLayout(inner); lay.setContentsMargins(48, 30, 48, 30); lay.setSpacing(18)
        h1 = QLabel("Explore Mathematics Differently."); h1.setObjectName("h1")
        sub = QLabel("Analyze, understand and visualize mathematical functions with precision."); sub.setObjectName("muted")
        sub.setStyleSheet("font-size:18px;")
        lay.addWidget(h1); lay.addWidget(sub)

        c = card()
        row = QHBoxLayout()
        self.inp = QLineEdit(); self.inp.setObjectName("bigInput"); self.inp.setPlaceholderText("Enter your function f(x)...")
        self.inp.returnPressed.connect(self.submit)
        self.inp.textChanged.connect(lambda: self.timer.start(450))
        btn_clear = QPushButton("Effacer"); btn_clear.clicked.connect(self.clear)
        btn_go = QPushButton("Analyser"); btn_go.setObjectName("primary"); btn_go.clicked.connect(self.submit)
        row.addWidget(QLabel("f(x) ="), 0); row.addWidget(self.inp, 1); row.addWidget(btn_clear); row.addWidget(btn_go)
        c.layout().addLayout(row)
        self.preview_box = QHBoxLayout(); self.preview = QLabel(""); self.preview.setObjectName("muted")
        self.preview_box.addWidget(self.preview); self.preview_box.addStretch()
        c.layout().addLayout(self.preview_box)
        self.err = QLabel(""); self.err.setObjectName("error"); self.err.setWordWrap(True); self.err.hide()
        c.layout().addWidget(self.err)
        hint = QLabel("Syntaxe : <b>^</b> puissance · <b>sqrt(x)</b> · <b>ln(x)</b> · <b>e^x</b> ou <b>exp(x)</b> · <b>|x−1|</b> · "
                      "<b>pi</b> · <b>sin, cos, tan</b> · multiplication implicite acceptée (2x, x sin(x))")
        hint.setObjectName("muted"); hint.setWordWrap(True); c.layout().addWidget(hint)
        ex_row = QHBoxLayout()
        b_ex = QPushButton("✨ Charger un exemple : f(x) = (x² + 1) / (x − 2)"); b_ex.clicked.connect(self.load_example)
        self.pw = QCheckBox("Fonction définie par morceaux")
        self.pw.toggled.connect(self._toggle_pw)
        ex_row.addWidget(b_ex); ex_row.addWidget(self.pw); ex_row.addStretch()
        c.layout().addLayout(ex_row)
        self.pw_edit = QPlainTextEdit(); self.pw_edit.setPlaceholderText("Un morceau par ligne :  expression ; condition\nx^2 ; x<1\n2x-1 ; sinon")
        self.pw_edit.setFixedHeight(90); self.pw_edit.hide(); c.layout().addWidget(self.pw_edit)

        self.opt_btn = QPushButton("⚙ Options avancées ▸"); self.opt_btn.setCheckable(True); self.opt_btn.toggled.connect(self._toggle_opts)
        c.layout().addWidget(self.opt_btn, 0, Qt.AlignmentFlag.AlignLeft)
        self.opts = QWidget(); g = QGridLayout(self.opts); g.setHorizontalSpacing(14)
        self.f_restrict = self._field(g, 0, 0, "Intervalle d'étude (obligatoire pour tan x…)", "[0 ; pi]")
        self.f_points = self._field(g, 0, 1, "Points à étudier (continuité / dérivabilité)", "0, 1")
        self.f_tan = self._field(g, 1, 0, "Abscisse a de la tangente", "1")
        self.f_g = self._field(g, 1, 1, "g(x) pour la position relative", "x"); self.f_g.setText("x")
        self.f_ks = self._field(g, 2, 0, "Valeurs k pour f(x) = k", "2, -1")
        self.f_rhs = self._field(g, 2, 1, "g(x) pour f(x) = g(x)", "x+1")
        self.f_inv = self._field(g, 3, 0, "Intervalle I pour la réciproque", "[1 ; +oo[")
        self.f_invpt = self._field(g, 3, 1, "Point b pour (f⁻¹)'(b)", "2")
        self.opts.hide(); c.layout().addWidget(self.opts)
        lay.addWidget(c)

        lay.addWidget(QLabel("Exemples rapides")); lay.itemAt(lay.count() - 1).widget().setObjectName("h2")
        chips = QHBoxLayout()
        for cat, items in list(EXAMPLES.items())[:6]:
            t, kw = items[0]
            b = QPushButton(f"{t}"); b.setObjectName("chip"); b.clicked.connect(lambda _=False, kw=kw: self.fill(Params(**kw), run=True))
            chips.addWidget(b)
        chips.addStretch(); lay.addLayout(chips); lay.addStretch()
        root = QVBoxLayout(self); root.setContentsMargins(0, 0, 0, 0); root.addWidget(scrolled(inner))
        self.timer = QTimer(self); self.timer.setSingleShot(True); self.timer.timeout.connect(self._preview)
        self.formula_color = "#e8eefc"

    @staticmethod
    def _field(grid, r, c, label, ph):
        box = QVBoxLayout(); l = QLabel(label); l.setObjectName("muted"); e = QLineEdit(); e.setPlaceholderText(ph)
        box.addWidget(l); box.addWidget(e)
        w = QWidget(); w.setLayout(box); box.setContentsMargins(0, 0, 0, 0); grid.addWidget(w, r, c)
        return e

    def _toggle_pw(self, on):
        self.pw_edit.setVisible(on); self.inp.setEnabled(not on)

    def _toggle_opts(self, on):
        self.opts.setVisible(on); self.opt_btn.setText("⚙ Options avancées " + ("▾" if on else "▸"))

    def clear(self):
        self.inp.clear(); self.pw_edit.clear(); self.err.hide(); self.preview.clear()
        for f in (self.f_restrict, self.f_points, self.f_tan, self.f_ks, self.f_rhs, self.f_inv, self.f_invpt):
            f.clear()
        self.f_g.setText("x")

    def load_example(self):
        self.pw.setChecked(False); self.inp.setText("(x^2+1)/(x-2)")

    def show_error(self, msg):
        self.err.setText("⚠️ " + msg); self.err.show()

    def _preview(self):
        txt = self.inp.text().strip()
        if not txt or self.pw.isChecked():
            self.preview.clear(); return
        try:
            e = parse_function(txt)
            png_label = FormulaLabel("f(x) = " + tx(e), self.formula_color)
            self.preview.setPixmap(png_label.pixmap()) if png_label.pixmap() else self.preview.setText(str(e))
            self.err.hide()
        except MathInputError as ex:
            self.preview.setText("…"); self.show_error(str(ex))

    def params(self) -> Params:
        pieces = None
        if self.pw.isChecked():
            pieces = []
            for ln in self.pw_edit.toPlainText().splitlines():
                if ln.strip():
                    e, _, cnd = ln.partition(";")
                    pieces.append((e.strip(), cnd.strip()))
        return Params(expr=self.inp.text(), pieces=pieces, restrict=self.f_restrict.text(), points=self.f_points.text(),
                      tangent_a=self.f_tan.text(), g_expr=self.f_g.text() or "x", ks=self.f_ks.text(), rhs_g=self.f_rhs.text(),
                      inv_interval=self.f_inv.text(), inv_point=self.f_invpt.text())

    def fill(self, p: Params, run=False):
        self.pw.setChecked(bool(p.pieces))
        self.inp.setText(p.expr or "")
        self.pw_edit.setPlainText("\n".join(f"{e} ; {c or 'sinon'}" for e, c in (p.pieces or [])))
        for fld, v in ((self.f_restrict, p.restrict), (self.f_points, p.points), (self.f_tan, p.tangent_a), (self.f_g, p.g_expr or "x"),
                       (self.f_ks, p.ks), (self.f_rhs, p.rhs_g), (self.f_inv, p.inv_interval), (self.f_invpt, p.inv_point)):
            fld.setText(v or "")
        if p.restrict or p.inv_interval or p.points or p.ks:
            self.opt_btn.setChecked(True)
        if run:
            self.submit()

    def submit(self):
        p = self.params()
        if not (p.pieces or p.expr.strip()):
            self.show_error("Saisissez une fonction."); return
        self.err.hide()
        self.analyze_requested.emit(p)


# ============================================================================ ANALYSEUR
class AnalyzerPage(QWidget):
    export_pdf = Signal()
    save_requested = Signal()
    open_graph = Signal()

    def __init__(self):
        super().__init__()
        self.res = None
        root = QVBoxLayout(self); root.setContentsMargins(32, 24, 32, 12); root.setSpacing(10)
        top = QHBoxLayout()
        self.head = QVBoxLayout(); top.addLayout(self.head, 1)
        b1 = QPushButton("⭐ Enregistrer"); b1.clicked.connect(self.save_requested)
        b2 = QPushButton("📄 Exporter en PDF"); b2.setObjectName("primary"); b2.clicked.connect(self.export_pdf)
        self.b_all = QPushButton("Tout déplier"); self.b_all.clicked.connect(self._toggle_all)
        for b in (self.b_all, b1, b2):
            top.addWidget(b)
        root.addLayout(top)
        self.body = QWidget(); self.vl = QVBoxLayout(self.body); self.vl.setSpacing(12); self.vl.setContentsMargins(0, 0, 8, 20)
        self.scroll = scrolled(self.body); root.addWidget(self.scroll, 1)
        self.sections = []
        self._expanded = False
        self.placeholder()

    def placeholder(self):
        self._clear()
        l = QLabel("Aucune analyse pour le moment.\nSaisissez une fonction sur l'accueil puis cliquez sur « Analyser »."); l.setObjectName("muted")
        l.setAlignment(Qt.AlignmentFlag.AlignCenter); self.vl.addWidget(l); self.vl.addStretch()

    def _clear(self):
        while self.vl.count():
            it = self.vl.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        while self.head.count():
            it = self.head.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        self.sections = []

    def show_result(self, res, p: Params, theme: str):
        self.res = res
        col = palette(theme)["formula"]
        self._clear()
        t = QLabel("Analyse de la fonction"); t.setObjectName("h2"); self.head.addWidget(t)
        self.head.addWidget(FormulaLabel("f(x) = " + res.title_tex if res.func.is_single() else "f \\ \\mathrm{définie\\ par\\ morceaux}", col))
        for i, sec in enumerate(res.sections):
            key = sec.key
            body = QWidget(); bl = QVBoxLayout(body); bl.setContentsMargins(6, 0, 0, 6); bl.setSpacing(10)
            for st in sec.steps:
                bl.addWidget(StepWidget(st, col))
            for tb in sec.tables:
                lab = QLabel(tb.title); lab.setObjectName("h2"); bl.addWidget(lab)
                bl.addWidget(VariationTable(tb))
                for n in tb.notes:
                    bl.addWidget(text_label("<i>Remarque : " + n + "</i>", "muted"))
            if key == "courbe":
                b = QPushButton("📈 Ouvrir l'espace graphique interactif"); b.setObjectName("primary"); b.clicked.connect(self.open_graph)
                bl.addWidget(b, 0, Qt.AlignmentFlag.AlignLeft)
            cs = CollapsibleSection(GLYPH.get(key, "•"), sec.title, body, expanded=(i == 0))
            self.sections.append(cs); self.vl.addWidget(cs)
        self.vl.addStretch()
        self._expanded = False; self.b_all.setText("Tout déplier")

    def _toggle_all(self):
        self._expanded = not self._expanded
        for s in self.sections:
            s.btn.setChecked(self._expanded); s._toggle()
        self.b_all.setText("Tout replier" if self._expanded else "Tout déplier")


# ============================================================================ GRAPHIQUES
class GraphPage(QWidget):
    TOGGLES = [("asym", "Asymptotes"), ("tangent", "Tangente"), ("inflexion", "Points d'inflexion"), ("zero", "Zéros"),
               ("yint", "Axe (Oy)"), ("max", "Maximums"), ("min", "Minimums"), ("inter", "Intersections f/g"),
               ("yx", "Droite y = x"), ("inv", "Réciproque"), ("g2", "Comparer avec g"), ("ortho", "Repère orthonormé")]

    def __init__(self, store: Store):
        super().__init__()
        self.store, self.res, self.g, self.dark = store, None, None, True
        self._busy = False
        root = QHBoxLayout(self); root.setContentsMargins(24, 20, 24, 16); root.setSpacing(14)
        left = QVBoxLayout()
        self.fig = Figure(figsize=(8, 6)); self.canvas = FigureCanvasQTAgg(self.fig); self.ax = self.fig.add_subplot(111)
        self.toolbar = NavigationToolbar2QT(self.canvas, self)
        self.coord = QLabel("Survolez la courbe pour lire les coordonnées"); self.coord.setObjectName("muted")
        left.addWidget(self.toolbar); left.addWidget(self.canvas, 1); left.addWidget(self.coord)
        root.addLayout(left, 1)
        side = card(); side.setFixedWidth(270)
        h = QLabel("Espace graphique"); h.setObjectName("h2"); side.layout().addWidget(h)
        self.checks = {}
        for k, lab in self.TOGGLES:
            cb = QCheckBox(lab); cb.setChecked(k not in ("yx", "ortho", "g2")); cb.toggled.connect(self.redraw); self.checks[k] = cb
            side.layout().addWidget(cb)
        row = QHBoxLayout()
        for txt, f in (("➖", 1.35), ("➕", 0.74)):
            b = QPushButton(txt); b.clicked.connect(lambda _=False, f=f: self.zoom(f)); row.addWidget(b)
        r = QPushButton("⟲ Vue"); r.clicked.connect(self.reset_view); row.addWidget(r)
        side.layout().addLayout(row)
        self.g_in = QLineEdit(); self.g_in.setPlaceholderText("g(x) pour comparer…"); self.g_in.returnPressed.connect(self.set_g)
        side.layout().addWidget(self.g_in)
        bg = QPushButton("Comparer"); bg.clicked.connect(self.set_g); side.layout().addWidget(bg)
        self.msg = QLabel(""); self.msg.setObjectName("muted"); self.msg.setWordWrap(True); side.layout().addWidget(self.msg)
        side.layout().addStretch(); root.addWidget(side)
        self.canvas.mpl_connect("motion_notify_event", self._motion)
        self.canvas.mpl_connect("scroll_event", self._wheel)
        self.ax.callbacks.connect("xlim_changed", lambda ax: self._resample_timer.start(180))
        self._resample_timer = QTimer(self); self._resample_timer.setSingleShot(True); self._resample_timer.timeout.connect(self._resample)

    # -- données
    def set_theme(self, theme):
        self.dark = theme == "dark"
        if self.res is not None:
            self.redraw()

    def set_result(self, res):
        self.res = res
        self.checks["inv"].setChecked(bool(res.inverse))
        self.checks["inv"].setEnabled(bool(res.inverse))
        self.checks["g2"].setChecked(False)
        self.msg.setText("")
        self.reset_view()

    def show_flags(self):
        return {k: cb.isChecked() for k, cb in self.checks.items()}

    def _style(self):
        bg = "#0b1330" if self.dark else "#ffffff"; fg = "#e8eefc" if self.dark else "#13203f"
        self.fig.set_facecolor(bg); self.ax.set_facecolor(bg)
        for s in self.ax.spines.values():
            s.set_color(fg)
        self.ax.tick_params(colors=fg)
        leg = self.ax.get_legend()
        if leg:
            leg.get_frame().set_facecolor(bg); leg.get_frame().set_edgecolor(fg)
            for t in leg.get_texts():
                t.set_color(fg)

    def reset_view(self):
        lo, hi = float(self.store.settings["xmin"]), float(self.store.settings["xmax"])
        self.draw_range(lo, hi, None)

    def draw_range(self, lo, hi, ylim):
        if self.res is None:
            return
        self._busy = True
        self.g = build_graph(self.res, lo, hi)
        self.ax.clear()
        draw_axes(self.ax, self.g, self.show_flags(), self.dark)
        self.ax.set_xlim(lo, hi)
        if ylim:
            self.ax.set_ylim(*ylim)
        if self.checks["ortho"].isChecked():
            self.ax.set_aspect("equal", adjustable="datalim")
        else:
            self.ax.set_aspect("auto")
        self._style(); self.canvas.draw_idle()
        self._busy = False

    def redraw(self, *_):
        if self.res is not None and self.g is not None:
            self.draw_range(*self.ax.get_xlim(), self.ax.get_ylim())

    def _resample(self):
        if self._busy or self.g is None:
            return
        lo, hi = self.ax.get_xlim()
        span = self.g["hi"] - self.g["lo"]
        if lo < self.g["lo"] - span or hi > self.g["hi"] + span or (hi - lo) > 2.5 * span or (hi - lo) < span / 2.5:
            self.draw_range(lo, hi, self.ax.get_ylim())

    def zoom(self, f, cx=None, cy=None):
        (x0, x1), (y0, y1) = self.ax.get_xlim(), self.ax.get_ylim()
        cx = (x0 + x1) / 2 if cx is None else cx; cy = (y0 + y1) / 2 if cy is None else cy
        self.ax.set_xlim(cx - (cx - x0) * f, cx + (x1 - cx) * f); self.ax.set_ylim(cy - (cy - y0) * f, cy + (y1 - cy) * f)
        self.canvas.draw_idle()

    def _wheel(self, ev):
        if ev.inaxes is self.ax and ev.xdata is not None:
            self.zoom(0.8 if ev.button == "up" else 1.25, ev.xdata, ev.ydata)

    def _motion(self, ev):
        if ev.inaxes is not self.ax or ev.xdata is None:
            return
        fy = None
        if self.g:
            for xs, ys in self.g["f"]:
                if len(xs) and xs[0] <= ev.xdata <= xs[-1]:
                    v = np.interp(ev.xdata, xs, ys)
                    fy = v if np.isfinite(v) else None
                    break
        s = f"x = {ev.xdata:.4f}    y = {ev.ydata:.4f}"
        if fy is not None:
            s += f"    f(x) ≈ {fy:.5f}"
        self.coord.setText(s)

    def set_g(self):
        if self.res is None or not self.g_in.text().strip():
            return
        try:
            self.res.g2 = Func.build(parse_function(self.g_in.text()))
            self.checks["g2"].setChecked(True); self.msg.setText("Comparaison affichée en vert.")
            self.redraw()
        except (MathInputError, Unsupported) as e:
            self.msg.setText("⚠️ " + str(e))


# ============================================================================ LISTES
class ListPage(QWidget):
    """Fonctions enregistrées / historique."""
    open_params = Signal(object)

    def __init__(self, store: Store, kind: str):
        super().__init__()
        self.store, self.kind = store, kind
        root = QVBoxLayout(self); root.setContentsMargins(40, 28, 40, 20); root.setSpacing(12)
        root.addLayout(title_block("Fonctions enregistrées" if kind == "saved" else "Historique",
                                   "Retrouvez vos fonctions et rouvrez leur analyse." if kind == "saved" else "Vos analyses récentes sont conservées automatiquement."))
        self.lst = QListWidget(); self.lst.itemDoubleClicked.connect(self._open); root.addWidget(self.lst, 1)
        row = QHBoxLayout()
        b_open = QPushButton("Ouvrir l'analyse"); b_open.setObjectName("primary"); b_open.clicked.connect(self._open)
        b_del = QPushButton("Supprimer" if kind == "saved" else "Effacer l'historique"); b_del.clicked.connect(self._delete)
        row.addWidget(b_open); row.addWidget(b_del); row.addStretch(); root.addLayout(row)
        self.refresh()

    def refresh(self):
        self.lst.clear()
        data = self.store.saved if self.kind == "saved" else self.store.history
        for d in data:
            title = d["name"] if self.kind == "saved" else d["label"]
            sub = (d.get("created") or d.get("time") or "") + ("   ·   " + label_of(params_from_dict(d["params"])) if self.kind == "saved" else "")
            it = QListWidgetItem(f"{title}\n{sub}"); it.setData(Qt.ItemDataRole.UserRole, d["params"]); self.lst.addItem(it)

    def _open(self, *_):
        it = self.lst.currentItem()
        if it:
            self.open_params.emit(params_from_dict(it.data(Qt.ItemDataRole.UserRole)))

    def _delete(self):
        if self.kind == "history":
            self.store.clear_history()
        else:
            it = self.lst.currentItem()
            if it:
                self.store.delete_saved(it.text().split("\n")[0])
        self.refresh()


class ExamplesPage(QWidget):
    open_params = Signal(object)

    def __init__(self):
        super().__init__()
        inner = QWidget(); lay = QVBoxLayout(inner); lay.setContentsMargins(40, 28, 40, 28); lay.setSpacing(14)
        lay.addLayout(title_block("Bibliothèque d'exemples", "Cliquez sur une fonction pour lancer son analyse complète."))
        for cat, items in EXAMPLES.items():
            c = card(); l = QLabel(cat); l.setObjectName("h2"); c.layout().addWidget(l)
            row = QHBoxLayout()
            for t, kw in items:
                b = QPushButton(t); b.setObjectName("chip"); b.clicked.connect(lambda _=False, kw=kw: self.open_params.emit(Params(**kw)))
                row.addWidget(b)
            row.addStretch(); c.layout().addLayout(row); lay.addWidget(c)
        lay.addStretch()
        root = QVBoxLayout(self); root.setContentsMargins(0, 0, 0, 0); root.addWidget(scrolled(inner))


class SettingsPage(QWidget):
    theme_changed = Signal(str)

    def __init__(self, store: Store):
        super().__init__()
        self.store = store
        root = QVBoxLayout(self); root.setContentsMargins(40, 28, 40, 20); root.setSpacing(14)
        root.addLayout(title_block("Paramètres"))
        c = card(); form = QFormLayout(); form.setSpacing(14); c.layout().addLayout(form)
        self.lang = QComboBox(); self.lang.addItems(["Français", "English (interface bientôt disponible)"])
        self.lang.model().item(1).setEnabled(False)
        self.theme = QComboBox(); self.theme.addItems(["Sombre", "Clair"]); self.theme.setCurrentIndex(0 if store.settings["theme"] == "dark" else 1)
        self.theme.currentIndexChanged.connect(lambda i: (store.set("theme", "dark" if i == 0 else "light"), self.theme_changed.emit("dark" if i == 0 else "light")))
        self.xmin = QDoubleSpinBox(); self.xmax = QDoubleSpinBox()
        for s, k in ((self.xmin, "xmin"), (self.xmax, "xmax")):
            s.setRange(-1000, 1000); s.setValue(float(store.settings[k])); s.valueChanged.connect(lambda v, k=k: store.set(k, v))
        self.ortho = QCheckBox("Repère orthonormé par défaut"); self.ortho.setChecked(bool(store.settings["ortho"]))
        self.ortho.toggled.connect(lambda v: store.set("ortho", v))
        self.dir = QLineEdit(store.settings["save_dir"]); self.dir.editingFinished.connect(lambda: store.set("save_dir", self.dir.text()))
        bd = QPushButton("Parcourir…"); bd.clicked.connect(self._browse)
        rowd = QHBoxLayout(); rowd.addWidget(self.dir, 1); rowd.addWidget(bd)
        form.addRow("Langue", self.lang); form.addRow("Thème", self.theme); form.addRow("Graphique : x min", self.xmin)
        form.addRow("Graphique : x max", self.xmax); form.addRow("", self.ortho); form.addRow("Dossier d'export par défaut", rowd)
        root.addWidget(c)
        info = QLabel(f"{APP_NAME} {APP_VERSION} — données utilisateur : {store.folder}"); info.setObjectName("muted"); info.setWordWrap(True)
        root.addWidget(info); root.addStretch()

    def _browse(self):
        d = QFileDialog.getExistingDirectory(self, "Dossier d'export", self.dir.text())
        if d:
            self.dir.setText(d); self.store.set("save_dir", d)


class AboutPage(QWidget):
    def __init__(self):
        super().__init__()
        root = QVBoxLayout(self); root.setContentsMargins(40, 28, 40, 20)
        c = card()
        t = QLabel(APP_NAME); t.setObjectName("h1"); c.layout().addWidget(t)
        for s in (APP_SUBTITLE, APP_TAGLINE):
            l = QLabel(s); l.setObjectName("muted"); l.setStyleSheet("font-size:18px;"); c.layout().addWidget(l)
        c.layout().addWidget(text_label(
            f"Version {APP_VERSION}<br><br>Assistant d'étude de fonctions pour le programme de 2BAC (Maroc). "
            "Les calculs sont effectués avec <b>SymPy</b> puis contrôlés numériquement (<b>mpmath, NumPy</b>). "
            "Chaque résultat indique son statut : prouvé, vérifié numériquement, approché ou non déterminé.<br><br>"
            "Polices : Inter (licence SIL OFL). Bibliothèques : SymPy, NumPy, SciPy, Matplotlib, ReportLab, PySide6 (Qt)."))
        root.addWidget(c); root.addStretch()
