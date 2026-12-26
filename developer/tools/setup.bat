@echo off
rem Puts Python and what the program needs in the folder developer\python. Nothing goes into Windows; delete the folder to undo.
rem Needs Windows 10 or newer: curl and tar are part of it. PriceOverlay.exe runs this the first time and shows the number in setup.step.
setlocal
cd /d "%~dp0.."
set "V=3.13.17"
set "SHA=b26ca4b4ee51e157836049934d2b8eabd55939be296f3130254251b6df96ec2f"
set "SYS=%SystemRoot%\System32"

>setup.step echo 1
echo Downloading Python %V% from python.org
"%SYS%\curl.exe" -fL --retry 3 -o setup.zip "https://www.python.org/ftp/python/%V%/python-%V%-amd64.zip"
if errorlevel 1 goto fail

>setup.step echo 2
"%SYS%\certutil.exe" -hashfile setup.zip SHA256 >setup.sum
"%SYS%\findstr.exe" "%SHA%" setup.sum
if errorlevel 1 (
  echo The file is not the one from python.org
  goto fail
)
if exist python rmdir /s /q python
mkdir python
"%SYS%\tar.exe" -xf setup.zip -C python
if errorlevel 1 goto fail

>setup.step echo 3
echo Installing the packages
python\python.exe -m pip install --disable-pip-version-check --no-warn-script-location -r src\requirements.txt
if errorlevel 1 goto fail
python\python.exe -c "import tkinter, numpy, cv2, PIL"
if errorlevel 1 goto fail

echo ok>python\ok
>setup.step echo 4
del setup.zip setup.sum
exit /b 0

:fail
if exist setup.zip del setup.zip
echo Could not finish.
exit /b 1
