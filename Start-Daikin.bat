@echo off
cd /d "%~dp0"
where pythonw >nul 2>nul || (echo Python not found. Install Python 3 from https://www.python.org/downloads/ ^(tick "Add python.exe to PATH"^). & pause & exit /b 1)
start "" pythonw daikin_onecta_app.pyw
