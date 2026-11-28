# MATHÉMATICA — application de bureau Windows

Interface PySide6 (fenêtre native, sans navigateur) construite **par-dessus le moteur mathématique existant** (`analyseur/`, inchangé
dans ses calculs ; ajout d'un 16e bloc « Tableau de signes »). Streamlit (`app.py`) reste disponible pour un usage web.

## Obtenir MATHEMATICA.exe et Setup_MATHEMATICA.exe
**Option A — sur un PC Windows 10/11 :** installer Python 3.10–3.12 (« Add to PATH ») et Inno Setup 6, puis double-cliquer `build_windows.bat`.
**Option B — sans rien installer (GitHub) :** déposer ce dossier dans un dépôt GitHub, onglet *Actions* → *Build MATHEMATICA (Windows)* → *Run workflow*.
Le serveur Windows compile, lance l'auto-test de l'exécutable, construit l'installateur et publie les fichiers à télécharger.
Résultats : `dist\MATHEMATICA\MATHEMATICA.exe` (dossier autonome) et `dist\Setup_MATHEMATICA.exe` (installateur).
(Les fichiers sont nommés sans accent pour la fiabilité des outils ; le nom affiché partout est « MATHÉMATICA ».)

## Lancer depuis les sources
```
pip install -r requirements-desktop.txt
python tools/make_assets.py          # logo, icône .ico, écran de démarrage
python run_mathematica.py
```
## Tests
`python -m unittest discover -s tests` (moteur + stockage) · `python tests/smoke_gui_stub.py` (logique de l'interface avec Qt simulé).

## Architecture
```
mathematica/  main.py (splash, démarrage, --selftest) · window.py (fenêtre sans cadre, navigation, threads) · pages.py
              widgets.py (fond mathématique, barre de titre, cartes, formules, tableaux) · theme.py (QSS sombre/clair)
              storage.py (JSON dans %APPDATA%\MATHEMATICA : préférences, enregistrées, historique) · examples.py
analyseur/    moteur mathématique (SymPy) · report.py (PDF avec marque et pagination) · plotting.py
assets/       logo.png · icon.ico · splash.png · fonts/ (Inter, licence SIL OFL)
installer/    MATHEMATICA.iss (Inno Setup) · version_info.txt      MATHEMATICA.spec (PyInstaller, dossier autonome)
```
Les données utilisateur sont dans `%APPDATA%\MATHEMATICA` : l'installateur et la désinstallation n'y touchent pas (mises à jour sans perte).
