@echo off
rem One-time setup of CHATBOT_FYP on a Windows computer. Double-click it, or run it from a terminal.
rem Needs Python 3.12 and Node.js 24 installed first (Client_Setup_Guide.pdf, Step 1).
setlocal
cd /d "%~dp0"
echo.
echo === CHATBOT_FYP one-time setup ===
echo This takes about 1 hour the first time, mostly downloading the built-in AI (about 5 GB).
echo.

py -3.12 --version >nul 2>nul
if errorlevel 1 (
  echo Python 3.12 is not installed. Install it first: see Client_Setup_Guide.pdf, Step 1.
  goto :fail
)
where npm >nul 2>nul
if errorlevel 1 (
  echo Node.js is not installed. Install it first: see Client_Setup_Guide.pdf, Step 1.
  goto :fail
)

cd backend
rem A venv copied from another computer does not work here: make a new one
if exist venv\Scripts\python.exe (
  venv\Scripts\python.exe -c "pass" >nul 2>nul
  if errorlevel 1 rmdir /s /q venv
)
if not exist venv\Scripts\python.exe (
  echo [1/6] Creating the Python environment...
  py -3.12 -m venv venv
  if errorlevel 1 goto :fail
)
echo [2/6] Installing the backend's Python packages...
venv\Scripts\python.exe -m pip install --upgrade pip --quiet
venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto :fail
echo [3/6] Creating the database...
venv\Scripts\python.exe manage.py migrate
if errorlevel 1 goto :fail
echo [4/6] Downloading the built-in AI and search models, about 5 GB. If this stops, run setup.bat again: it continues.
venv\Scripts\python.exe manage.py download_llm
if errorlevel 1 goto :fail
echo [5/6] Adding the sample past paper...
venv\Scripts\python.exe manage.py load_samples
if errorlevel 1 goto :fail

cd ..\Past_Papers
echo [6/6] Installing the website's packages. Yellow "npm warn" lines are normal...
call npm ci
if errorlevel 1 goto :fail

echo.
echo === Setup complete ===
echo Start the app with start.bat. Make a teacher an admin with make-admin.bat.
echo.
pause
exit /b 0

:fail
echo.
echo Setup stopped because of the error above. Fix it and run setup.bat again;
echo finished steps are skipped or quick the second time.
echo.
pause
exit /b 1
