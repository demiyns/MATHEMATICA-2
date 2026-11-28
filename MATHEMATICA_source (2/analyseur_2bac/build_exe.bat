@echo off
REM === Construit dist\Analyseur2BAC\Analyseur2BAC.exe (Windows, Python 3.10-3.12 requis) ===
python -m venv .venv_build || goto :err
call .venv_build\Scripts\activate.bat
pip install -r requirements.txt pyinstaller || goto :err
pyinstaller --noconfirm --clean --onedir --name Analyseur2BAC ^
  --collect-all streamlit --collect-all plotly --collect-all reportlab ^
  --collect-data matplotlib --collect-submodules sympy --collect-submodules mpmath ^
  --copy-metadata streamlit --copy-metadata plotly --copy-metadata sympy ^
  --add-data "app.py;." --add-data "analyseur;analyseur" --paths . ^
  launcher.py || goto :err
echo.
echo Termine : dist\Analyseur2BAC\Analyseur2BAC.exe  (copiez tout le dossier dist\Analyseur2BAC)
pause
exit /b 0
:err
echo ERREUR pendant la construction.
pause
exit /b 1
