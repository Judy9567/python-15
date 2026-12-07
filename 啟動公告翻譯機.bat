@echo off
rem Notice Translator launcher for Windows. Double-click to start.
rem This file must be in the same folder as app.py.
cd /d "%~dp0"
title Notice Translator

echo === Starting Notice Translator ===

if not exist "app.py" (
  echo [ERROR] app.py not found. Put this file in the same folder as app.py.
  pause
  exit /b 1
)

rem 1. First run: create the virtual environment
if not exist ".venv\Scripts\python.exe" echo First run: creating virtual environment...
if not exist ".venv\Scripts\python.exe" py -3.12 -m venv .venv >nul 2>&1
if not exist ".venv\Scripts\python.exe" py -3 -m venv .venv >nul 2>&1
if not exist ".venv\Scripts\python.exe" python -m venv .venv >nul 2>&1
if not exist ".venv\Scripts\python.exe" "%USERPROFILE%\anaconda3\python.exe" -m venv .venv >nul 2>&1
if not exist ".venv\Scripts\python.exe" "C:\ProgramData\anaconda3\python.exe" -m venv .venv >nul 2>&1
if not exist ".venv\Scripts\python.exe" (
  echo [ERROR] Python not found. Install Python 3.12 from python.org and tick "Add python.exe to PATH".
  pause
  exit /b 1
)

rem 2. First run, or requirements.txt changed: install packages
fc /b "requirements.txt" ".venv\requirements.installed" >nul 2>&1
if errorlevel 1 (
  echo Installing packages, the first time takes 1-2 minutes...
  ".venv\Scripts\python.exe" -m pip install -q -r requirements.txt
  if errorlevel 1 (
    echo [ERROR] Package install failed. Check your internet connection.
    pause
    exit /b 1
  )
  copy /y "requirements.txt" ".venv\requirements.installed" >nul
)

rem 3. Skip the Streamlit e-mail question on first start
if not exist "%USERPROFILE%\.streamlit\credentials.toml" (
  mkdir "%USERPROFILE%\.streamlit" 2>nul
  >"%USERPROFILE%\.streamlit\credentials.toml" echo [general]
  >>"%USERPROFILE%\.streamlit\credentials.toml" echo email = ""
)

rem 4. Warn when there is no .env
if not exist ".env" echo [NOTE] No .env file: only the demo notices will work. Paste text and image upload need the AI key.

echo.
echo The browser will open automatically. Close this window to stop the system.
echo.
".venv\Scripts\python.exe" -m streamlit run app.py
echo.
echo The system has stopped.
pause
