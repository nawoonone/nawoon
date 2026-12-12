@echo off
chcp 65001 >nul
cd /d "%~dp0"

REM py 런처 우선, 없으면 pythonw, 없으면 python
where pyw >nul 2>&1
if %errorlevel%==0 (
    start "" pyw "quick_upload_deploy.py"
    exit /b 0
)
where pythonw >nul 2>&1
if %errorlevel%==0 (
    start "" pythonw "quick_upload_deploy.py"
    exit /b 0
)
where python >nul 2>&1
if %errorlevel%==0 (
    start "" python "quick_upload_deploy.py"
    exit /b 0
)

echo.
echo [오류] Python이 설치되어 있지 않거나 PATH에 없습니다.
echo https://www.python.org/downloads/ 에서 설치하세요.
echo 설치 시 "Add Python to PATH" 체크박스를 반드시 선택하세요.
echo.
pause
exit /b 1