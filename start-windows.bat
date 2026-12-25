@echo off
cd /d "%~dp0"
py -m pip install --quiet -r requirements.txt || goto :err
py server.py
pause
exit /b
:err
echo Setup failed. Install Python from python.org and tick "Add python.exe to PATH".
pause
