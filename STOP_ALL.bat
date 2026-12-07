@echo off
cd /d "%~dp0"
echo Stopping Saju ML...
for /f "tokens=5" %%P in ('netstat -ano 2^>nul ^| findstr ":5000" ^| findstr "LISTENING"') do taskkill /F /PID %%P >nul 2>&1
for /f "tokens=5" %%P in ('netstat -ano 2^>nul ^| findstr ":8501" ^| findstr "LISTENING"') do taskkill /F /PID %%P >nul 2>&1
taskkill /FI "WINDOWTITLE eq Saju-Kakao-Skill*" /F >nul 2>&1
taskkill /FI "WINDOWTITLE eq Saju-Web-App*" /F >nul 2>&1
taskkill /FI "WINDOWTITLE eq Saju-Tunnel*" /F >nul 2>&1
taskkill /FI "WINDOWTITLE eq Saju-Tunnel-Log*" /F >nul 2>&1
taskkill /IM cloudflared.exe /F >nul 2>&1
echo Done.
timeout /t 2 >nul
