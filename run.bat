@echo off
rem Runs the program with a window that shows its messages. The first time it gets Python by itself, see developer\tools\setup.bat
cd /d "%~dp0developer"
if exist .venv\ok (
  .venv\Scripts\python src\app.py
  goto end
)
if not exist python\ok (
  call tools\setup.bat
  if not exist python\ok goto end
)
python\python.exe src\app.py
:end
if not errorlevel 1 exit /b 0
echo.
echo Could not start. Check the internet connection and try again.
pause
