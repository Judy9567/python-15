@echo off
chcp 65001 >nul
rem 公告翻譯機：在檔案總管雙擊這個檔案就會啟動系統（Windows 用）
rem 這個檔案要和 app.py 放在同一個資料夾。
cd /d "%~dp0"
title 公告翻譯機

echo === 公告翻譯機 啟動中 ===

if exist "app.py" goto has_app
echo 找不到 app.py：這個檔案要放在 app.py 同一層資料夾。
goto fail
:has_app

rem 1. 第一次執行：建立虛擬環境
if exist ".venv\Scripts\python.exe" goto has_venv
echo 第一次執行，建立虛擬環境...
py -3.12 -m venv .venv >nul 2>&1
if exist ".venv\Scripts\python.exe" goto has_venv
py -3 -m venv .venv >nul 2>&1
if exist ".venv\Scripts\python.exe" goto has_venv
python -m venv .venv >nul 2>&1
if exist ".venv\Scripts\python.exe" goto has_venv
"%USERPROFILE%\anaconda3\python.exe" -m venv .venv >nul 2>&1
if exist ".venv\Scripts\python.exe" goto has_venv
"C:\ProgramData\anaconda3\python.exe" -m venv .venv >nul 2>&1
if exist ".venv\Scripts\python.exe" goto has_venv
echo 找不到 Python。請到 python.org 安裝 Python 3.12，安裝時勾選 Add python.exe to PATH。
goto fail
:has_venv

rem 2. 第一次執行，或 requirements.txt 改過：安裝套件
fc /b "requirements.txt" ".venv\requirements.installed" >nul 2>&1
if not errorlevel 1 goto deps_ok
echo 安裝套件中（第一次大約需要 1-2 分鐘）...
".venv\Scripts\python.exe" -m pip install -q -r requirements.txt
if not errorlevel 1 goto pip_ok
echo 安裝套件失敗，請確認網路。
goto fail
:pip_ok
copy /y "requirements.txt" ".venv\requirements.installed" >nul
:deps_ok

rem 3. 跳過 Streamlit 第一次啟動時詢問 Email 的步驟
if exist "%USERPROFILE%\.streamlit\credentials.toml" goto cred_ok
mkdir "%USERPROFILE%\.streamlit" 2>nul
>"%USERPROFILE%\.streamlit\credentials.toml" echo [general]
>>"%USERPROFILE%\.streamlit\credentials.toml" echo email = ""
:cred_ok

rem 4. 沒有 .env 時提醒
if not exist ".env" echo 注意：沒有 .env，只能用「示範公告」；「貼上文字」和「上傳圖片」需要 AI 金鑰。

echo.
echo 瀏覽器會自動打開系統。用完直接關掉這個視窗，系統就會停止。
echo.
".venv\Scripts\python.exe" -m streamlit run app.py
echo.
pause
exit /b 0

:fail
echo.
pause
exit /b 1
