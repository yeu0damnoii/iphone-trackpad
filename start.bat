@echo off
rem Double-click this file in File Explorer to start iPhone Trackpad on Windows.
rem First run: it creates the .venv folder and installs the packages (needs internet).
rem New PIN (un-pair every phone): run  start.bat --new-pin  in a terminal.

cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo First run: creating the Python environment...
    py -3 -m venv .venv || python -m venv .venv
)
if not exist ".venv\Scripts\python.exe" (
    echo.
    echo Python was not found. Install it from https://www.python.org/downloads/
    echo and tick "Add python.exe to PATH" in the installer, then try again.
    pause
    exit /b 1
)

call ".venv\Scripts\activate.bat"
python -m pip install --quiet --disable-pip-version-check -r requirements.txt
python server\start.py %*
pause
