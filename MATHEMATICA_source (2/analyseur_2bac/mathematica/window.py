"""Fenêtre principale : barre de titre personnalisée, navigation latérale, calculs en tâche de fond."""
from __future__ import annotations
import io
import os
import time

from PySide6.QtCore import Qt, QThread, Signal, QPropertyAnimation, QEasingCurve
from PySide6.QtGui import QIcon, QCursor
from PySide6.QtWidgets import (QApplication, QButtonGroup, QFileDialog, QFrame, QGraphicsOpacityEffect, QHBoxLayout,
                               QInputDialog, QMessageBox, QPushButton, QStackedWidget, QVBoxLayout, QWidget)

from analyseur.analyzer import analyze
from analyseur.core import Unsupported
from analyseur.parser import MathInputError
from . import APP_NAME
from .pages import AboutPage, AnalyzerPage, ExamplesPage, GraphPage, HomePage, ListPage, SettingsPage
from .paths import resource
from .storage import Store, label_of
from .theme import palette, qss
from .widgets import LoadingOverlay, MathBackground, TitleBar

EDGE = 6


class AnalysisWorker(QThread):
    """Exécute l'analyse hors du thread de l'interface (l'interface reste fluide)."""
    done = Signal(object)
    failed = Signal(str)

    def __init__(self, params):
        super().__init__()
        self.params = params

    def run(self):
        try:
            self.done.emit(analyze(self.params))
        except (MathInputError, Unsupported) as e:
            self.failed.emit(str(e))
        except Exception as e:  # noqa : l'application ne doit jamais s'arrêter sur une erreur de calcul
            self.failed.emit(f"Erreur inattendue ({type(e).__name__}) : {e}")


class PdfWorker(QThread):
    done = Signal(bytes)
    failed = Signal(str)

    def __init__(self, res, params, path_title):
        super().__init__()
        self.res, self.params, self.title = res, params, path_title

    def run(self):
        try:
            from analyseur.plotting import build_graph
            from analyseur.report import build_pdf, graph_png_bytes
            g = build_graph(self.res, -6, 6)
            png = graph_png_bytes(g, dict(asym=True, tangent=True, inv=bool(self.res.inverse), g2=False, zero=True, yint=True,
                                          max=True, min=True, inflexion=True))
            self.done.emit(build_pdf(self.res, png, self.title, resource("assets", "logo.png")))
        except Exception as e:  # noqa
            self.failed.emit(f"{type(e).__name__} : {e}")


NAV = [("⌂", "Accueil"), ("ƒ", "Analyseur de fonctions"), ("∿", "Graphiques"), ("★", "Fonctions enregistrées"),
       ("⟲", "Historique"), ("∑", "Exemples"), ("⚙", "Paramètres"), ("ⓘ", "À propos")]


class MainWindow(QWidget):
    def __init__(self, store: Store):
        super().__init__()
        self.store = store
        self.res = self.params = None
        self.worker = None
        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(QIcon(resource("assets", "icon.ico")))
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)
        self.setMouseTracking(True)
        self.setMinimumSize(1000, 660)
        outer = QVBoxLayout(self); outer.setContentsMargins(EDGE, EDGE, EDGE, EDGE)
        self.bg = MathBackground(); outer.addWidget(self.bg)
        col = QVBoxLayout(self.bg); col.setContentsMargins(0, 0, 0, 0); col.setSpacing(0)
        self.title = TitleBar(self); col.addWidget(self.title)
        row = QHBoxLayout(); row.setSpacing(0); col.addLayout(row, 1)
        # sidebar
        side = QFrame(); side.setObjectName("sidebar"); side.setFixedWidth(250)
        sl = QVBoxLayout(side); sl.setContentsMargins(14, 18, 14, 14); sl.setSpacing(6)
        self.group = QButtonGroup(self); self.group.setExclusive(True)
        for i, (g, name) in enumerate(NAV):
            b = QPushButton(f"  {g}    {name}"); b.setObjectName("nav"); b.setCheckable(True); b.setCursor(Qt.CursorShape.PointingHandCursor)
            self.group.addButton(b, i); sl.addWidget(b)
        sl.addStretch()
        row.addWidget(side)
        # pages
        self.stack = QStackedWidget(); row.addWidget(self.stack, 1)
        self.home = HomePage(store); self.analyzer = AnalyzerPage(); self.graph = GraphPage(store)
        self.saved = ListPage(store, "saved"); self.hist = ListPage(store, "history"); self.examples = ExamplesPage()
        self.settings = SettingsPage(store); self.about = AboutPage()
        for w in (self.home, self.analyzer, self.graph, self.saved, self.hist, self.examples, self.settings, self.about):
            self.stack.addWidget(w)
        self.group.idToggled.connect(lambda i, on: on and self.go(i))
        self.group.button(0).setChecked(True)
        self.home.analyze_requested.connect(self.run_analysis)
        for p in (self.saved, self.hist, self.examples):
            p.open_params.connect(lambda prm: (self.home.fill(prm), self.run_analysis(prm)))
        self.analyzer.save_requested.connect(self.save_current)
        self.analyzer.export_pdf.connect(self.export_pdf)
        self.analyzer.open_graph.connect(lambda: self.group.button(2).setChecked(True))
        self.settings.theme_changed.connect(self.apply_theme)
        self.overlay = LoadingOverlay(self.bg)
        self.apply_theme(store.settings["theme"])
        self.fade = QPropertyAnimation(self, b"windowOpacity", self)

    # -- thème
    def apply_theme(self, name):
        p = palette(name)
        QApplication.instance().setStyleSheet(qss(p))
        self.bg.set_dark(p["dark"])
        self.home.formula_color = p["formula"]
        self.graph.set_theme(name)
        if self.res is not None:
            self.analyzer.show_result(self.res, self.params, name)

    # -- navigation avec fondu
    def go(self, i):
        self.stack.setCurrentIndex(i)
        w = self.stack.currentWidget()
        eff = QGraphicsOpacityEffect(w); w.setGraphicsEffect(eff)
        a = QPropertyAnimation(eff, b"opacity", w); a.setDuration(220); a.setStartValue(0.0); a.setEndValue(1.0)
        a.setEasingCurve(QEasingCurve.Type.OutCubic); a.finished.connect(lambda: w.setGraphicsEffect(None))
        a.start(); self._anim = a
        if i == 3:
            self.saved.refresh()
        if i == 4:
            self.hist.refresh()

    def show_animated(self):
        self.setWindowOpacity(0.0)
        self.showMaximized()
        self.fade.setDuration(450); self.fade.setStartValue(0.0); self.fade.setEndValue(1.0)
        self.fade.setEasingCurve(QEasingCurve.Type.OutCubic); self.fade.start()

    # -- analyse en tâche de fond
    def run_analysis(self, params):
        if self.worker is not None and self.worker.isRunning():
            return
        self.overlay.show_("Analyse en cours…")
        self.worker = AnalysisWorker(params)
        self.worker.done.connect(lambda res, p=params: self._on_done(res, p))
        self.worker.failed.connect(self._on_fail)
        self.worker.start()

    def _on_done(self, res, params):
        self.overlay.hide_()
        self.res, self.params = res, params
        self.store.add_history(params)
        self.analyzer.show_result(res, params, self.store.settings["theme"])
        self.graph.set_result(res)
        self.hist.refresh()
        self.group.button(1).setChecked(True)

    def _on_fail(self, msg):
        self.overlay.hide_()
        self.group.button(0).setChecked(True)
        self.home.show_error(msg)

    # -- enregistrer / PDF
    def save_current(self):
        if not self.params:
            return
        name, ok = QInputDialog.getText(self, "Enregistrer la fonction", "Nom :", text=label_of(self.params)[:40])
        if ok and name.strip():
            self.store.save_function(name.strip(), self.params); self.saved.refresh()

    def export_pdf(self):
        if self.res is None:
            return
        default = os.path.join(self.store.settings["save_dir"], f"MATHEMATICA_{time.strftime('%Y%m%d_%H%M')}.pdf")
        path, _ = QFileDialog.getSaveFileName(self, "Exporter l'analyse en PDF", default, "PDF (*.pdf)")
        if not path:
            return
        self.overlay.show_("Création du PDF…")
        self.pdfw = PdfWorker(self.res, self.params, "Fonction étudiée : " + label_of(self.params))

        def ok(data):
            self.overlay.hide_()
            try:
                with open(path, "wb") as f:
                    f.write(data)
                QMessageBox.information(self, APP_NAME, f"PDF enregistré :\n{path}")
            except OSError as e:
                QMessageBox.warning(self, APP_NAME, f"Impossible d'écrire le fichier : {e}")

        def ko(msg):
            self.overlay.hide_(); QMessageBox.warning(self, APP_NAME, "Échec de l'export PDF : " + msg)

        self.pdfw.done.connect(ok); self.pdfw.failed.connect(ko); self.pdfw.start()

    # -- redimensionnement par les bords (fenêtre sans cadre)
    def _edges(self, pos):
        e = Qt.Edge(0)
        if pos.x() <= EDGE: e |= Qt.Edge.LeftEdge
        if pos.x() >= self.width() - EDGE: e |= Qt.Edge.RightEdge
        if pos.y() <= EDGE: e |= Qt.Edge.TopEdge
        if pos.y() >= self.height() - EDGE: e |= Qt.Edge.BottomEdge
        return e

    def mouseMoveEvent(self, ev):
        if self.isMaximized():
            return
        e = self._edges(ev.position().toPoint())
        L, R, T, B = Qt.Edge.LeftEdge, Qt.Edge.RightEdge, Qt.Edge.TopEdge, Qt.Edge.BottomEdge
        if e in (L, R): self.setCursor(Qt.CursorShape.SizeHorCursor)
        elif e in (T, B): self.setCursor(Qt.CursorShape.SizeVerCursor)
        elif e in (L | T, R | B): self.setCursor(Qt.CursorShape.SizeFDiagCursor)
        elif e in (R | T, L | B): self.setCursor(Qt.CursorShape.SizeBDiagCursor)
        else: self.unsetCursor()

    def mousePressEvent(self, ev):
        if ev.button() == Qt.MouseButton.LeftButton and not self.isMaximized():
            e = self._edges(ev.position().toPoint())
            if e and self.windowHandle():
                self.windowHandle().startSystemResize(e)

    def resizeEvent(self, ev):
        super().resizeEvent(ev)
        if hasattr(self, "overlay"):
            self.overlay.setGeometry(self.bg.rect())
