@echo off
REM Builds DaikinOnecta.exe (needs Python 3 on PATH)
cd /d "%~dp0"
python -m pip install --upgrade pyinstaller || goto :err
python -m PyInstaller --noconfirm --onefile --windowed --name DaikinOnecta daikin_onecta_app.pyw || goto :err
echo.
echo Done: dist\DaikinOnecta.exe
pause
exit /b 0
:err
echo Build failed.
pause
exit /b 1
