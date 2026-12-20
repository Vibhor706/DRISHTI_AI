@echo off
setlocal
set PYTHONUTF8=1
cd /d "%~dp0"
echo Checking Python and local environment...
if not exist ".venv\Scripts\python.exe" (
 py -3.12 -m venv .venv || py -3.13 -m venv .venv || python -m venv .venv || goto fail
)
set "PY=.venv\Scripts\python.exe"
if exist ".venv\installed" (
 "%PY%" check_setup.py >>setup.log 2>&1 && goto launch
 echo Checking for missing packages...
)

 echo Installing packages. First setup needs internet. See setup.log for progress.
 "%PY%" -m pip install --disable-pip-version-check -r requirements.txt >>setup.log 2>&1 || goto fail
 "%PY%" check_setup.py >>setup.log 2>&1 || goto fail
 echo ready>.venv\installed
:launch
echo Opening Drishti. Use Quit or Ctrl+C to close.
"%PY%" -m drishti app || goto fail
exit /b 0
:fail
echo Launch failed. Check Python 3.12 or 3.13, setup.log and studio.log.
pause
exit /b 1
