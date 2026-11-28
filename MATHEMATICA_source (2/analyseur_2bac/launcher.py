"""Point d'entrée de l'application empaquetée (.exe) : démarre Streamlit et ouvre le navigateur."""
import multiprocessing
import os
import sys


def base_dir():
    return getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))


if __name__ == "__main__":
    multiprocessing.freeze_support()
    sys.path.insert(0, base_dir())
    os.chdir(base_dir())
    from streamlit.web import cli as stcli
    sys.argv = ["streamlit", "run", os.path.join(base_dir(), "app.py"),
                "--global.developmentMode=false", "--server.headless=false",
                "--browser.gatherUsageStats=false", "--server.fileWatcherType=none"]
    sys.exit(stcli.main())
