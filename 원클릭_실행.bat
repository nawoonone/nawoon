@echo off
chcp 65001 > nul
title Nawoon AI Saju Setup
color 0A

echo ====================================================
echo       Nawoon AI Saju One-Click Launcher
echo ====================================================
echo.

:: 1. Python check
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed or not in PATH.
    echo Please install Python and check "Add Python to PATH".
    pause
    exit /b
)

:: 2. Create Virtual Environment
if not exist "venv" (
    echo [1/4] Creating virtual environment...
    python -m venv venv
)

:: 3. Activate Virtual Environment
echo [2/4] Activating virtual environment...
call venv\Scripts\activate.bat

:: 4. Install Requirements
echo [3/4] Installing required libraries... (First time takes 1-2 mins)
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [ERROR] Failed to install libraries. Check your internet.
    pause
    exit /b
)

:: 5. Setup API Key
if not exist ".streamlit" mkdir .streamlit
if not exist ".streamlit\secrets.toml" (
    echo.
    echo ====================================================
    echo Please enter your OpenAI API Key.
    echo ====================================================
    set /p API_KEY="API Key (sk-...): "
    echo OPENAI_API_KEY = "%API_KEY%" > .streamlit\secrets.toml
    echo [INFO] API Key saved successfully.
)

:: 6. Copy PDF
if exist "전자책.pdf" (
    if not exist "uploaded_book.pdf" (
        echo [INFO] Found PDF book, copying for AI training...
        copy "전자책.pdf" "uploaded_book.pdf" >nul
    )
)

:: 7. Run Streamlit
echo.
echo [4/4] Starting Streamlit AI App...
echo.
echo Do NOT close this window while using the app.
echo ====================================================
streamlit run app.py

echo.
echo App has stopped.
pause