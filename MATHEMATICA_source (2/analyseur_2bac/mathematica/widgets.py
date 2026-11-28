"""Widgets personnalisés : fond mathématique, barre de titre, cartes, formules, sections repliables, tableaux."""
from __future__ import annotations
import math
import random

from PySide6.QtCore import Qt, QTimer, QRectF, QPointF, Signal
from PySide6.QtGui import (QBrush, QColor, QFont, QLinearGradient, QPainter, QPen, QPixmap, QPainterPath, QIcon)
from PySide6.QtWidgets import (QFrame, QGraphicsDropShadowEffect, QHBoxLayout, QLabel, QPushButton, QSizePolicy,
                               QTableWidget, QTableWidgetItem, QToolButton, QVBoxLayout, QWidget, QHeaderView, QAbstractItemView)

from analyseur.report import formula_png, rich
from analyseur.tables import to_grid
from .paths import resource
from . import APP_NAME


# ----------------------------------------------------------------------------- fond
class MathBackground(QWidget):
    """Dégradé marine + symboles, courbes et repères très discrets (mis en cache)."""
    SYMS = "∫∑π√∞Δ∂≈∈ƒ′"

    def __init__(self, parent=None):
        super().__init__(parent)
        self.dark = True
        self._cache = None

    def set_dark(self, dark: bool):
        self.dark = dark
        self._cache = None
        self.update()

    def resizeEvent(self, e):
        self._cache = None
        super().resizeEvent(e)

    def _render(self):
        w, h = max(self.width(), 1), max(self.height(), 1)
        pm = QPixmap(w, h)
        p = QPainter(pm)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        g = QLinearGradient(0, 0, w, h)
        if self.dark:
            g.setColorAt(0, QColor("#070d24")); g.setColorAt(0.55, QColor("#0d1740")); g.setColorAt(1, QColor("#1b1450"))
            ink = QColor(130, 170, 255)
        else:
            g.setColorAt(0, QColor("#f4f7fd")); g.setColorAt(1, QColor("#dfe8f8"))
            ink = QColor(40, 70, 160)
        p.fillRect(0, 0, w, h, g)
        rnd = random.Random(11)
        f = QFont("Inter", 30)
        p.setFont(f)
        for _ in range(max(12, w * h // 70000)):
            c = QColor(ink); c.setAlpha(rnd.randint(10, 24)); p.setPen(c)
            p.drawText(QPointF(rnd.randint(0, w), rnd.randint(20, h)), rnd.choice(self.SYMS))
        for k in range(4):                                     # courbes
            c = QColor(56, 214, 255) if self.dark else QColor(10, 143, 209); c.setAlpha(22); p.setPen(QPen(c, 1.6))
            path = QPainterPath()
            y0 = h * (0.25 + 0.2 * k)
            path.moveTo(0, y0)
            for x in range(0, w + 8, 8):
                path.lineTo(x, y0 + 38 * math.sin(x / (110 + 25 * k) + k))
            p.drawPath(path)
        c = QColor(ink); c.setAlpha(12); p.setPen(QPen(c, 1))  # repère
        ox, oy = int(w * 0.82), int(h * 0.78)
        p.drawLine(ox - 170, oy, ox + 170, oy); p.drawLine(ox, oy - 120, ox, oy + 120)
        for t in range(-6, 7):
            p.drawLine(ox + t * 25, oy - 4, ox + t * 25, oy + 4)
        p.end()
        return pm

    def paintEvent(self, e):
        if self._cache is None or self._cache.size() != self.size():
            self._cache = self._render()
        QPainter(self).drawPixmap(0, 0, self._cache)


# ----------------------------------------------------------------------------- titre / fenêtre
class TitleBar(QWidget):
    def __init__(self, window):
        super().__init__(window)
        self.setObjectName("titlebar")
        self.win = window
        lay = QHBoxLayout(self)
        lay.setContentsMargins(12, 0, 0, 0)
        lay.setSpacing(8)
        logo = QLabel()
        logo.setPixmap(QPixmap(resource("assets", "logo.png")).scaled(24, 24, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        name = QLabel(APP_NAME); name.setObjectName("brand")
        sub = QLabel("Advanced Function Analyzer"); sub.setObjectName("muted")
        lay.addWidget(logo); lay.addWidget(name); lay.addWidget(sub); lay.addStretch()
        self.b_min, self.b_max, self.b_close = QPushButton("—"), QPushButton("▢"), QPushButton("✕")
        for b, n in ((self.b_min, "winbtn"), (self.b_max, "winbtn"), (self.b_close, "closebtn")):
            b.setObjectName(n); b.setCursor(Qt.CursorShape.ArrowCursor); lay.addWidget(b)
        self.b_min.clicked.connect(window.showMinimized)
        self.b_max.clicked.connect(self.toggle_max)
        self.b_close.clicked.connect(window.close)
        self.setFixedHeight(34)

    def toggle_max(self):
        if self.win.isMaximized():
            self.win.showNormal(); self.b_max.setText("▢")
        else:
            self.win.showMaximized(); self.b_max.setText("❐")

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton and not self.win.isMaximized():
            h = self.win.windowHandle()
            if h is not None:
                h.startSystemMove()          # déplacement natif (compatible Windows 11 Snap)

    def mouseDoubleClickEvent(self, e):
        self.toggle_max()


class Spinner(QWidget):
    """Animation de chargement : arc dégradé en rotation."""
    def __init__(self, parent=None, size=64):
        super().__init__(parent)
        self.angle = 0
        self.setFixedSize(size, size)
        self.t = QTimer(self); self.t.timeout.connect(self._tick)

    def start(self): self.t.start(16)
    def stop(self): self.t.stop()

    def _tick(self):
        self.angle = (self.angle + 6) % 360
        self.update()

    def paintEvent(self, e):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(6, 6, self.width() - 12, self.height() - 12)
        p.setPen(QPen(QColor(255, 255, 255, 30), 5)); p.drawEllipse(r)
        for i in range(60):
            c = QColor(56, 214, 255) if i < 30 else QColor(150, 110, 255)
            c.setAlpha(int(255 * (1 - i / 60)))
            p.setPen(QPen(c, 5, cap=Qt.PenCapStyle.RoundCap))
            p.drawArc(r, int(-(self.angle + i * 2) * 16), -2 * 16)


class LoadingOverlay(QWidget):
    def __init__(self, parent):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, False)
        lay = QVBoxLayout(self); lay.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.spin = Spinner(self, 72)
        self.msg = QLabel("Analyse en cours…"); self.msg.setObjectName("h2"); self.msg.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self.spin, 0, Qt.AlignmentFlag.AlignCenter); lay.addWidget(self.msg)
        self.hide()

    def paintEvent(self, e):
        QPainter(self).fillRect(self.rect(), QColor(5, 9, 28, 190))

    def show_(self, text="Analyse en cours…"):
        self.msg.setText(text); self.setGeometry(self.parent().rect()); self.raise_(); self.show(); self.spin.start()

    def hide_(self):
        self.spin.stop(); self.hide()


# ----------------------------------------------------------------------------- cartes et formules
def card(layout=None, margins=(22, 20, 22, 20)) -> QFrame:
    f = QFrame(); f.setObjectName("card")
    sh = QGraphicsDropShadowEffect(f); sh.setBlurRadius(28); sh.setOffset(0, 6); sh.setColor(QColor(0, 0, 0, 90)); f.setGraphicsEffect(sh)
    lay = layout or QVBoxLayout()
    lay.setContentsMargins(*margins); lay.setSpacing(12)
    f.setLayout(lay)
    return f


class FormulaLabel(QLabel):
    """Affiche une formule LaTeX (rendue par mathtext, hors ligne)."""
    def __init__(self, tex: str, color: str = "#e8eefc", parent=None):
        super().__init__(parent)
        png = formula_png(tex, color)
        if png:
            pm = QPixmap(); pm.loadFromData(png)
            pm.setDevicePixelRatio(1.55)
            self.setPixmap(pm)
        else:
            self.setText(tex)
        self.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)


def text_label(html: str, name: str = "") -> QLabel:
    l = QLabel(html); l.setWordWrap(True); l.setTextFormat(Qt.TextFormat.RichText)
    l.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    if name:
        l.setObjectName(name)
    return l


class StepWidget(QFrame):
    def __init__(self, step, formula_color):
        super().__init__()
        self.setObjectName("step")
        lay = QVBoxLayout(self); lay.setContentsMargins(18, 14, 18, 14); lay.setSpacing(8)
        head = QHBoxLayout()
        t = text_label(f"<b style='font-size:16px'>{rich(step.title)}</b>")
        head.addWidget(t, 1)
        good = step.status.startswith(("prouvé", "vérifié"))
        pill = QLabel(step.status); pill.setObjectName("pill_ok" if good else "pill_warn")
        head.addWidget(pill, 0, Qt.AlignmentFlag.AlignTop)
        lay.addLayout(head)
        if step.rule:
            lay.addWidget(text_label("<b>Règle / théorème</b><br>" + rich(step.rule), "rule"))
        for line in step.calc:
            lay.addWidget(FormulaLabel(line, formula_color))
        if step.result:
            lay.addWidget(text_label("<b>Résultat</b><br>" + rich(step.result), "result" if good else "rule"))
        if step.explain:
            lay.addWidget(text_label("<i>💬 En français simple : " + rich(step.explain) + "</i>", "muted"))


class CollapsibleSection(QWidget):
    def __init__(self, glyph: str, title: str, body: QWidget, expanded=False):
        super().__init__()
        lay = QVBoxLayout(self); lay.setContentsMargins(0, 0, 0, 0); lay.setSpacing(8)
        self.btn = QToolButton(); self.btn.setObjectName("sechead"); self.btn.setCheckable(True); self.btn.setChecked(expanded)
        self.btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        self.btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.glyph, self.title = glyph, title
        self.btn.clicked.connect(self._toggle)
        self.body = body; body.setVisible(expanded)
        lay.addWidget(self.btn); lay.addWidget(body)
        self._refresh()

    def _toggle(self):
        self.body.setVisible(self.btn.isChecked()); self._refresh()

    def _refresh(self):
        self.btn.setText(f"  {self.glyph}   {self.title}   {'▾' if self.btn.isChecked() else '▸'}")


class VariationTable(QTableWidget):
    """Rend un TableData (signes / variations / concavité) comme dans les manuels."""
    def __init__(self, t):
        grid = to_grid(t)
        super().__init__(len(grid), len(grid[0]))
        self.horizontalHeader().setVisible(False); self.verticalHeader().setVisible(False)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        for r, row in enumerate(grid):
            for c, txt in enumerate(row):
                it = QTableWidgetItem("" if txt == "////" else txt)
                it.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if txt == "////":
                    it.setBackground(QBrush(QColor(150, 170, 220, 140), Qt.BrushStyle.BDiagPattern))
                if r == 2 and txt in ("↗", "↘", "→", "∪", "∩"):
                    f = it.font(); f.setPointSize(20); it.setFont(f); it.setForeground(QColor("#ff6b81"))
                if c == 0:
                    f = it.font(); f.setItalic(True); f.setBold(True); it.setFont(f)
                    it.setBackground(QColor(56, 214, 255, 40))
                self.setItem(r, c, it)
        self.resizeColumnsToContents()
        for r in range(len(grid)):
            self.setRowHeight(r, 64 if (r == 2) else 40)
        for c in range(len(grid[0])):
            self.setColumnWidth(c, max(self.columnWidth(c) + 22, 52))
        h = sum(self.rowHeight(r) for r in range(len(grid))) + 6
        self.setFixedHeight(h + (16 if self.horizontalScrollBar().isVisible() else 0))
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
