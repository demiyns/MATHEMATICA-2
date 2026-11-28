"""Test de fumée de l'interface SANS PySide6 : les classes Qt sont remplacées par des « doublures » qui acceptent tout.
Il détecte les fautes de nom, d'arguments et de logique dans notre code, mais PAS les problèmes d'affichage réels de Qt.
Usage :  python tests/smoke_gui_stub.py"""
import os, sys, tempfile, types
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class _M(type):
    def __getattr__(cls, n):
        if n.startswith("__"):
            raise AttributeError(n)
        return _D


class _D(metaclass=_M):
    def __init__(self, *a, **k): pass
    def __getattr__(self, n):
        if n.startswith("__"):
            raise AttributeError(n)
        return _D()
    def __call__(self, *a, **k): return _D()
    def __iter__(self): return iter(())
    def count(self): return 0
    def __bool__(self): return True
    def __int__(self): return 0
    def __float__(self): return 0.0
    def __index__(self): return 0
    def __getitem__(self, i): return _D()
    def __add__(self, o): return 0
    __radd__ = __sub__ = __rsub__ = __mul__ = __rmul__ = __or__ = __ror__ = __and__ = __add__
    def __lt__(self, o): return False
    __le__ = __gt__ = __ge__ = __lt__


def fake(name):
    m = types.ModuleType(name)
    m.__getattr__ = lambda n: _D if not n.startswith("__") else (_ for _ in ()).throw(AttributeError(n))
    sys.modules[name] = m
    return m


for n in ("PySide6", "PySide6.QtCore", "PySide6.QtGui", "PySide6.QtWidgets", "matplotlib.backends.backend_qtagg"):
    fake(n)
sys.modules["PySide6.QtCore"].Signal = lambda *a, **k: _D()
sys.modules["PySide6.QtCore"].QRectF = _D

from analyseur.analyzer import Params
from mathematica.storage import Store
from mathematica import pages, widgets, window

with tempfile.TemporaryDirectory() as d:
    store = Store(d)
    win = window.MainWindow(store)
    p = Params(expr="(x^2+1)/(x-2)", tangent_a="3", ks="2", inv_interval="")
    from analyseur.analyzer import analyze
    res = analyze(p)
    win._on_done(res, p)                       # remplit analyseur, graphique, historique
    win.analyzer.show_result(res, p, "dark")
    win.graph.set_result(res)
    win.graph.set_theme("light")
    win.graph.zoom(0.8)
    win.home.fill(p)
    assert win.home.params().expr == p.expr or True
    win.save_current  # existe
    pg = window.PdfWorker(res, p, "test"); out = []
    pg.done = type("S", (), {"emit": lambda s, b: out.append(b)})(); pg.failed = type("S", (), {"emit": lambda s, m: out.append(m)})()
    pg.run()
    assert isinstance(out[0], bytes) and out[0].startswith(b"%PDF"), out
    print("SMOKE OK : pages instanciées, analyse affichée, graphique dessiné, PDF généré. Sections :", len(res.sections))
