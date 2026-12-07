@echo off
setlocal EnableExtensions EnableDelayedExpansion
cd /d "%~dp0"
title Saju ML FINAL - Full Launch

echo ============================================================
echo   Saju ML FINAL - Full Launch
echo   Folder: %cd%
echo ============================================================
echo.

REM ----- 0) app check -----
if not exist "app_final.py" (
    if not exist "app.py" (
        echo [ERROR] app_final.py / app.py not found.
        pause
        exit /b 1
    )
)

REM ----- 1) Python -----
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not in PATH.
    echo Install Python 3.10+ and check "Add python.exe to PATH".
    pause
    exit /b 1
)
echo [1/6] Python OK
python --version

REM ----- 2) clear cache -----
echo [2/6] Clear __pycache__ ...
if exist "saju_ml\__pycache__" rmdir /s /q "saju_ml\__pycache__" 2>nul
if exist "__pycache__" rmdir /s /q "__pycache__" 2>nul
if exist ".streamlit\cache" rmdir /s /q ".streamlit\cache" 2>nul

REM ----- 3) package marker -----
if not exist "saju_ml\__init__.py" (
    if not exist "saju_ml" mkdir saju_ml
    type nul > "saju_ml\__init__.py"
)

REM ----- 4) dependencies (quiet, non-fatal) -----
echo [3/6] Install / update packages (first run may take a few minutes)...
python -m pip install --upgrade pip -q 2>nul
if exist "requirements.txt" (
    python -m pip install -r requirements.txt -q
) else (
    python -m pip install streamlit requests pandas scipy scikit-learn joblib tqdm -q
)
python -m pip install korean-saju -q 2>nul
python -m pip install sajupy lunardate -q 2>nul
echo       Packages done.

REM ----- 5) env -----
echo [4/6] Environment ...
set STREAMLIT_BROWSER_GATHER_USAGE_STATS=false
set PYTHONUNBUFFERED=1
set PYTHONIOENCODING=utf-8
if not defined SAJU_API_KEY (
    if exist "config\saju_api_key.txt" (
        set /p SAJU_API_KEY=<"config\saju_api_key.txt"
        echo       Loaded SAJU_API_KEY from config\saju_api_key.txt
    ) else (
        echo       SAJU_API_KEY not set - local engines will be used
        echo       Optional: set SAJU_API_KEY=sajuapi_free_XXXX or use app UI
    )
) else (
    echo       SAJU_API_KEY is set - Saju API engine enabled
)

REM ----- 6) open browser then run Streamlit -----
echo [5/6] Open browser in 3 seconds ...
echo [6/6] Start Streamlit -^> http://localhost:8501
echo.
echo   Stop server: Ctrl+C
echo   Features: Daily loop / Timeline / Premium / myeongshik / chat / Saju API
echo ============================================================
echo.

start "" cmd /c "timeout /t 3 /nobreak >nul && start http://localhost:8501/"

if exist "app_final.py" (
    python -m streamlit run app_final.py --server.headless true --server.maxUploadSize=5 --browser.gatherUsageStats false
) else (
    python -m streamlit run app.py --server.headless true --server.maxUploadSize=5 --browser.gatherUsageStats false
)

echo.
echo Streamlit exited. Code=%ERRORLEVEL%
pause
endlocal
