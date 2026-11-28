"""Point d'entrée de MATHÉMATICA : écran de démarrage, chargement du moteur, fenêtre principale."""
import ctypes
import multiprocessing
import os
import sys
import time


def selftest() -> int:
    """Vérification sans fenêtre (utilisée par la compilation) : moteur, PDF, Qt importable.
    Le résultat est écrit dans %TEMP%\\mathematica_selftest.txt (un exécutable « fenêtré » n'a pas de console)."""
    import tempfile
    out = os.path.join(tempfile.gettempdir(), "mathematica_selftest.txt")
    try:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from analyseur.analyzer import Params, analyze
        from analyseur.report import build_pdf
        from PySide6.QtWidgets import QApplication
        app = QApplication([])
        res = analyze(Params(expr="(x^2+1)/(x-2)"))
        assert len(res.sections) == 16, "sections manquantes"
        assert build_pdf(res, None, "selftest").startswith(b"%PDF"), "PDF invalide"
        from mathematica import window, pages  # noqa : import complet de l'interface
        open(out, "w").write("SELFTEST OK")
        return 0
    except Exception as e:  # noqa
        open(out, "w").write(f"SELFTEST ECHEC : {type(e).__name__} : {e}")
        return 1


def main() -> int:
    multiprocessing.freeze_support()
    if "--selftest" in sys.argv:
        return selftest()
    if sys.platform == "win32":
        try:   # icône propre dans la barre des tâches
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("MATHEMATICA.FunctionAnalyzer.1")
        except Exception:
            pass
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QFont, QFontDatabase, QGuiApplication, QIcon, QPixmap
    from PySide6.QtWidgets import QApplication, QMessageBox, QSplashScreen
    from mathematica.paths import resource
    app = QApplication(sys.argv)
    app.setApplicationName("MATHÉMATICA")
    app.setWindowIcon(QIcon(resource("assets", "icon.ico")))
    fdir = resource("assets", "fonts")
    if os.path.isdir(fdir):
        for f in os.listdir(fdir):
            QFontDatabase.addApplicationFont(os.path.join(fdir, f))
    app.setFont(QFont("Inter", 10))
    splash = QSplashScreen(QPixmap(resource("assets", "splash.png")), Qt.WindowType.WindowStaysOnTopHint)
    splash.show()

    def msg(t):
        splash.showMessage(t, Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignLeft, Qt.GlobalColor.white)
        app.processEvents()

    try:
        msg("   Chargement du moteur de calcul symbolique…")
        import sympy  # noqa
        msg("   Chargement des bibliothèques numériques et graphiques…")
        import numpy, scipy, matplotlib  # noqa
        msg("   Préparation de l'interface…")
        from analyseur import analyzer  # noqa
        from mathematica.storage import Store
        from mathematica.window import MainWindow
        store = Store()
        win = MainWindow(store)
        msg("   Prêt.")
        time.sleep(0.4)
        win.show_animated()
        splash.finish(win)
    except Exception as e:  # noqa
        splash.close()
        QMessageBox.critical(None, "MATHÉMATICA", f"Le démarrage a échoué :\n{type(e).__name__} : {e}\n\n"
                             "Une dépendance est peut-être manquante : réinstallez l'application.")
        return 1
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
