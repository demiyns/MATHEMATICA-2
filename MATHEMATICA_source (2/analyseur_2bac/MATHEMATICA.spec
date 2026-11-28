# PyInstaller : dossier autonome (onedir) -> dist/MATHEMATICA/MATHEMATICA.exe (sans console)
# Le mode « un seul fichier » est volontairement évité : démarrage lent (extraction à chaque lancement) et faux positifs antivirus.
from PyInstaller.utils.hooks import collect_submodules, collect_data_files

hidden = collect_submodules("sympy") + collect_submodules("mpmath") + collect_submodules("scipy.optimize") + \
         ["matplotlib.backends.backend_qtagg", "matplotlib.backends.backend_agg"]
datas = [("assets", "assets")] + collect_data_files("matplotlib") + collect_data_files("sympy") + collect_data_files("reportlab")

a = Analysis(["run_mathematica.py"], pathex=["."], datas=datas, hiddenimports=hidden,
             excludes=["streamlit", "plotly", "tkinter", "IPython", "pytest", "PyQt5", "PyQt6", "PySide2"], noarchive=False)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="MATHEMATICA", icon="assets/icon.ico",
          console=False, disable_windowed_traceback=False, version="installer/version_info.txt")
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="MATHEMATICA")
