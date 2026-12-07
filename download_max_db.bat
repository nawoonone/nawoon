@echo off
cd /d "%~dp0"
echo Download maximum public DB...
python --version >nul 2>&1
if errorlevel 1 (
    echo Python not found
    pause
    exit /b 1
)
python -m pip install -q huggingface_hub requests tqdm pandas pyarrow
python data_setup.py
echo Done.
pause
