@echo off
setlocal
REM ============================================================
REM  Construit : dist\MATHEMATICA\MATHEMATICA.exe  puis  dist\Setup_MATHEMATICA.exe
REM  Prerequis : Windows 10/11 x64, Python 3.10-3.12 (cocher "Add to PATH"),
REM              Inno Setup 6 (https://jrsoftware.org/isdl.php) pour l'installateur.
REM ============================================================
python -m venv .venv_build || goto :err
call .venv_build\Scripts\activate.bat
python -m pip install --upgrade pip || goto :err
pip install -r requirements-desktop.txt "pyinstaller>=6.0" || goto :err
python tools\make_assets.py || goto :err
python -m unittest discover -s tests || goto :err
python -m PyInstaller --noconfirm --clean MATHEMATICA.spec || goto :err
echo === Auto-test de l'executable ===
start /wait "" dist\MATHEMATICA\MATHEMATICA.exe --selftest
type "%TEMP%\mathematica_selftest.txt"
set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if exist "%ISCC%" ("%ISCC%" installer\MATHEMATICA.iss || goto :err) else echo Inno Setup 6 introuvable : installateur non cree.
echo.
echo Termine. Voir le dossier dist\
pause
exit /b 0
:err
echo ERREUR pendant la construction.
pause
exit /b 1
