@echo off
rem Runs the program from its source code, in its own Python environment
cd /d "%~dp0developer"
if not exist .venv\ok (
  python -m venv .venv || goto fail
  .venv\Scripts\python -m pip install -r src\requirements.txt || goto fail
  echo ok> .venv\ok
)
.venv\Scripts\python src\app.py
if not errorlevel 1 exit /b 0
:fail
echo.
echo Could not start. Needs Python 3.12 or newer from python.org, with "Add python.exe to PATH" ticked.
pause
