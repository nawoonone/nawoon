@echo off
setlocal EnableExtensions EnableDelayedExpansion
cd /d "%~dp0"
title Saju ML FINAL OneClick

echo ============================================================
echo  Saju ML + Kakao FINAL one-click
echo  %cd%
echo ============================================================
echo.

if not exist "logs" mkdir "logs"
if not exist "tools" mkdir "tools"
if not exist "user_data\kakao" mkdir "user_data\kakao"
del /f /q logs\tunnel.log 2>nul
del /f /q logs\tunnel_url.txt 2>nul
del /f /q logs\kakao_skill_url.txt 2>nul
del /f /q logs\RESULT.txt 2>nul

echo [1/10] Python...
python --version >nul 2>&1
if errorlevel 1 (
  echo [FAIL] Python not found. Install Python 3.10+ with Add to PATH.
  pause
  exit /b 1
)
python --version

echo [2/10] Packages...
python -m pip install -q --upgrade pip 2>nul
python -m pip install -q streamlit requests pandas 2>nul
if exist requirements.txt python -m pip install -q -r requirements.txt 2>nul

echo [3/10] Stop old processes...
for /f "tokens=5" %%P in ('netstat -ano 2^>nul ^| findstr ":5000" ^| findstr "LISTENING"') do taskkill /F /PID %%P >nul 2>&1
for /f "tokens=5" %%P in ('netstat -ano 2^>nul ^| findstr ":8501" ^| findstr "LISTENING"') do taskkill /F /PID %%P >nul 2>&1
taskkill /IM cloudflared.exe /F >nul 2>&1
timeout /t 2 /nobreak >nul

echo [4/10] Kakao skill server :5000 ...
if not exist "kakao_bot_server.py" (
  echo [FAIL] kakao_bot_server.py missing
  pause
  exit /b 1
)
start "Saju-Kakao-Skill" cmd /k "cd /d "%cd%" && title Saju-Kakao-Skill && python kakao_bot_server.py 5000"
timeout /t 3 /nobreak >nul

set KOK=0
for /L %%i in (1,1,15) do (
  powershell -NoProfile -Command "try { (Invoke-WebRequest -UseBasicParsing http://127.0.0.1:5000/health -TimeoutSec 2).StatusCode } catch { 0 }" > "%TEMP%\saju_hc.txt" 2>nul
  set /p HC=<"%TEMP%\saju_hc.txt"
  if "!HC!"=="200" (
    set KOK=1
    goto K_OK
  )
  timeout /t 1 /nobreak >nul
)
:K_OK
if not "!KOK!"=="1" (
  echo [FAIL] Kakao server not responding. See Saju-Kakao-Skill window.
  pause
  exit /b 1
)
echo       OK health

echo [5/10] Web app :8501 ...
if exist "app_final.py" (set APP=app_final.py) else (set APP=app.py)
start "Saju-Web-App" cmd /k "cd /d "%cd%" && title Saju-Web-App && set STREAMLIT_BROWSER_GATHER_USAGE_STATS=false&& python -m streamlit run !APP! --server.headless true --server.port 8501 --browser.gatherUsageStats false"
timeout /t 5 /nobreak >nul
echo       OK web starting

echo [6/10] cloudflared...
set "CF="
where cloudflared >nul 2>&1
if not errorlevel 1 for /f "delims=" %%A in ('where cloudflared') do set "CF=%%A"
if not defined CF if exist "%cd%\tools\cloudflared.exe" set "CF=%cd%\tools\cloudflared.exe"
if not defined CF (
  echo       Downloading cloudflared...
  powershell -NoProfile -Command "try { Invoke-WebRequest -Uri 'https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe' -OutFile 'tools\cloudflared.exe' -UseBasicParsing; 'ok' } catch { $_.Exception.Message }"
  if exist "%cd%\tools\cloudflared.exe" set "CF=%cd%\tools\cloudflared.exe"
)
if not defined CF (
  echo [WARN] No cloudflared. Local only.
  goto WRITE_RESULT
)
echo       CF=!CF!

echo [7/10] Start tunnel...
start "Saju-Tunnel" cmd /k "cd /d "%cd%" && title Saju-Tunnel && "!CF!" tunnel --url http://127.0.0.1:5000 > logs\tunnel.log 2>&1 & type logs\tunnel.log & pause"

echo [8/10] Wait for public URL max 50s...
set "SKILL_URL="
set "TUNNEL_URL="
for /L %%i in (1,1,50) do (
  if exist logs\tunnel.log (
    for /f "delims=" %%U in ('powershell -NoProfile -Command "$t=Get-Content 'logs\tunnel.log' -Raw -EA SilentlyContinue; if ($t -match 'https://[a-z0-9-]+\.trycloudflare\.com') { $matches[0] }"') do set "TUNNEL_URL=%%U"
  )
  if defined TUNNEL_URL (
    set "SKILL_URL=!TUNNEL_URL!/kakao/skill"
    goto GOT_URL
  )
  timeout /t 1 /nobreak >nul
)
:GOT_URL
if defined SKILL_URL (
  echo !TUNNEL_URL!> logs\tunnel_url.txt
  echo !SKILL_URL!> logs\kakao_skill_url.txt
  echo       TUNNEL !TUNNEL_URL!
  echo       SKILL  !SKILL_URL!
) else (
  echo [WARN] URL not auto-detected. See Saju-Tunnel window.
)

:WRITE_RESULT
echo [9/10] Write RESULT...
> logs\RESULT.txt echo ========== SAJU ML KAKAO FINAL ==========
>> logs\RESULT.txt echo time: %date% %time%
>> logs\RESULT.txt echo.
>> logs\RESULT.txt echo [LOCAL]
>> logs\RESULT.txt echo web:         http://localhost:8501/
>> logs\RESULT.txt echo skill local: http://127.0.0.1:5000/kakao/skill
>> logs\RESULT.txt echo health:      http://127.0.0.1:5000/health
>> logs\RESULT.txt echo.
if defined SKILL_URL (
  >> logs\RESULT.txt echo [KAKAO OPEN BUILDER - paste this skill URL]
  >> logs\RESULT.txt echo !SKILL_URL!
  >> logs\RESULT.txt echo.
  >> logs\RESULT.txt echo 1. Open https://chatbot.kakao.com
  >> logs\RESULT.txt echo 2. Bot - Skill - set URL above
  >> logs\RESULT.txt echo 3. Link skill in scenario
  >> logs\RESULT.txt echo 4. Deploy and test in KakaoTalk
) else (
  >> logs\RESULT.txt echo [KAKAO] Tunnel URL not captured.
  >> logs\RESULT.txt echo Copy https://xxxx.trycloudflare.com from Saju-Tunnel
  >> logs\RESULT.txt echo Use: https://xxxx.trycloudflare.com/kakao/skill
)
>> logs\RESULT.txt echo.
>> logs\RESULT.txt echo [TEST]
>> logs\RESULT.txt echo start
>> logs\RESULT.txt echo 1990-05-15 male 14h
>> logs\RESULT.txt echo today fortune
>> logs\RESULT.txt echo.
>> logs\RESULT.txt echo Keep: Saju-Kakao-Skill / Saju-Web-App / Saju-Tunnel
>> logs\RESULT.txt echo Stop: STOP_ALL.bat
>> logs\RESULT.txt echo Then run: VERIFY_FINAL.bat
>> logs\RESULT.txt echo ===========================================

echo [10/10] Open browser + notepad...
start "" "http://localhost:8501/"
timeout /t 1 /nobreak >nul
start "" "http://127.0.0.1:5000/kakao/skill"
timeout /t 1 /nobreak >nul
if defined TUNNEL_URL start "" "!TUNNEL_URL!/kakao/skill"
if exist logs\kakao_skill_url.txt start "" notepad logs\kakao_skill_url.txt
if exist logs\RESULT.txt start "" notepad logs\RESULT.txt

echo.
echo ============================================================
echo  FINAL STATUS
echo ============================================================
echo  Web:        http://localhost:8501/
echo  Skill page: http://127.0.0.1:5000/kakao/skill
if defined SKILL_URL (
  echo  Kakao URL:  !SKILL_URL!
  echo  SUCCESS - paste Kakao URL into OpenBuilder.
) else (
  echo  Kakao URL:  see Saju-Tunnel / logs\RESULT.txt
)
echo  Verify: VERIFY_FINAL.bat
echo  Stop:   STOP_ALL.bat
echo ============================================================
pause
endlocal
