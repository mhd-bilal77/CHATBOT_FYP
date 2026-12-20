@echo off
rem Makes an existing account an admin (teacher). The person signs up on the website first.
setlocal
cd /d "%~dp0backend"
if not exist venv\Scripts\python.exe (
  echo The app is not set up yet. Run setup.bat first.
  pause
  exit /b 1
)
echo The account must already exist: sign up on the website first.
set /p EMAIL=Email of the account to make an admin:
venv\Scripts\python.exe manage.py make_admin "%EMAIL%"
echo.
pause
