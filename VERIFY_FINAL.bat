@echo off
setlocal EnableExtensions EnableDelayedExpansion
cd /d "%~dp0"
title Saju ML VERIFY FINAL
echo ============================================================
echo  VERIFY FINAL
echo ============================================================
echo.
set ERR=0

echo [1] Kakao health :5000
powershell -NoProfile -Command "try { (Invoke-WebRequest -UseBasicParsing http://127.0.0.1:5000/health -TimeoutSec 3).Content } catch { 'FAIL' }" > "%TEMP%\v1.txt" 2>nul
set /p V1=<"%TEMP%\v1.txt"
echo     !V1!
echo !V1! | findstr /i "ok" >nul || set ERR=1

echo [2] Kakao skill page
powershell -NoProfile -Command "try { $r=Invoke-WebRequest -UseBasicParsing http://127.0.0.1:5000/kakao/skill -TimeoutSec 3; if ($r.StatusCode -eq 200) { 'OK page' } else { 'FAIL' } } catch { 'FAIL' }" > "%TEMP%\v2.txt" 2>nul
set /p V2=<"%TEMP%\v2.txt"
echo     !V2!
echo !V2! | findstr /i "OK" >nul || set ERR=1

echo [3] Web :8501
powershell -NoProfile -Command "try { $r=Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8501/ -TimeoutSec 3; 'OK' } catch { 'FAIL or starting' }" > "%TEMP%\v3.txt" 2>nul
set /p V3=<"%TEMP%\v3.txt"
echo     !V3!

echo [4] Skill URL file
if exist logs\kakao_skill_url.txt (
  echo     FOUND:
  type logs\kakao_skill_url.txt
) else (
  echo     missing logs\kakao_skill_url.txt
  set ERR=1
)

echo [5] Public URL if present
if exist logs\kakao_skill_url.txt (
  powershell -NoProfile -Command "try { $u=(Get-Content 'logs\kakao_skill_url.txt' -Raw).Trim(); $r=Invoke-WebRequest -UseBasicParsing $u -TimeoutSec 15; if ($r.StatusCode -eq 200) { 'OK public' } else { 'BAD' } } catch { 'FAIL public' }" > "%TEMP%\v5.txt" 2>nul
  set /p V5=<"%TEMP%\v5.txt"
  echo     !V5!
)

echo.
if "!ERR!"=="0" (
  echo ============================================================
  echo  VERIFY PASS - ready for Kakao OpenBuilder
  if exist logs\kakao_skill_url.txt type logs\kakao_skill_url.txt
  echo ============================================================
) else (
  echo ============================================================
  echo  VERIFY FAIL - run START_KAKAO.bat again
  echo ============================================================
)
pause
endlocal
