@echo off
cd /d "%~dp0"
title Saju ML Local
echo Local only (no tunnel)
python --version >nul 2>&1
if errorlevel 1 (
  echo Python required
  pause
  exit /b 1
)
for /f "tokens=5" %%P in ('netstat -ano 2^>nul ^| findstr ":5000" ^| findstr "LISTENING"') do taskkill /F /PID %%P >nul 2>&1
for /f "tokens=5" %%P in ('netstat -ano 2^>nul ^| findstr ":8501" ^| findstr "LISTENING"') do taskkill /F /PID %%P >nul 2>&1
start "Saju-Kakao-Skill" cmd /k "cd /d "%cd%" && python kakao_bot_server.py 5000"
timeout /t 2 /nobreak >nul
if exist app_final.py (set A=app_final.py) else (set A=app.py)
start "Saju-Web-App" cmd /k "cd /d "%cd%" && python -m streamlit run %A% --server.port 8501"
timeout /t 4 /nobreak >nul
start http://localhost:8501/
start http://127.0.0.1:5000/
echo Web http://localhost:8501/
echo Bot http://127.0.0.1:5000/
pause
