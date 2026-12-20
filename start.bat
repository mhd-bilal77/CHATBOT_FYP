@echo off
rem Starts CHATBOT_FYP: the engine (backend) and the website, each in its own window.
rem Keep both windows open while the app is in use; close them to stop it.
setlocal
cd /d "%~dp0"
if not exist backend\venv\Scripts\python.exe goto :nosetup
if not exist Past_Papers\node_modules goto :nosetup

start "CHATBOT_FYP engine - keep this window open" /d "%~dp0backend" cmd /k venv\Scripts\python.exe manage.py runserver --noreload
start "CHATBOT_FYP website - keep this window open" /d "%~dp0Past_Papers" cmd /k npm start

echo.
echo The app is starting in two new windows. Keep them open while you use it.
echo The website opens in your browser in about a minute: http://localhost:3000
echo The AI needs about 20 seconds more to load before its first answer.
echo To stop the app, close those two windows.
echo.
timeout /t 15 >nul 2>nul
exit /b 0

:nosetup
echo The app is not set up yet. Run setup.bat first.
pause
exit /b 1
