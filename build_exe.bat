@echo off
rem Build NamLinhShield.exe tren may Windows (Python 3.10+).
setlocal
python -m pip install -r requirements.txt pyinstaller || goto :err
python -m PyInstaller --onefile --noconsole --name NamLinhShield --icon assets\app.ico --collect-all customtkinter --add-data "shield\data;shield\data" run_shield.py || goto :err
echo.
echo Xong: dist\NamLinhShield.exe
pause
exit /b 0
:err
echo [LOI] Build that bai.
pause
exit /b 1
