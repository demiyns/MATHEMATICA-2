import os
import sys


def resource(*parts) -> str:
    """Chemin d'une ressource (fonctionne en développement et dans l'exécutable PyInstaller)."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return os.path.join(base, *parts)
