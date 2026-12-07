@echo off
setlocal EnableDelayedExpansion
cd /d "%~dp0"
echo === 1. LOCAL health ===
powershell -NoProfile -Command "try { (Invoke-WebRequest http://127.0.0.1:5000/health -UseBasicParsing).Content } catch { $_.Exception.Message }"
echo.
echo === 2. LOCAL skill POST ===
powershell -NoProfile -Command "$body = '{\"userRequest\":{\"user\":{\"id\":\"test\"},\"utterance\":\"start\"}}'; try { $r = Invoke-WebRequest -Uri 'http://127.0.0.1:5000/kakao/skill' -Method POST -Body $body -ContentType 'application/json; charset=utf-8' -UseBasicParsing; $r.Content.Substring(0, [Math]::Min(400, $r.Content.Length)) } catch { $_.Exception.Message }"
echo.
if exist logs\kakao_skill_url.txt (
  set /p SU=<logs\kakao_skill_url.txt
  echo === 3. PUBLIC URL ===
  echo !SU!
  echo === 4. PUBLIC skill POST ===
  powershell -NoProfile -Command "$u=(Get-Content 'logs\kakao_skill_url.txt' -Raw).Trim(); $body='{\"userRequest\":{\"user\":{\"id\":\"test\"},\"utterance\":\"start\"}}'; try { $r=Invoke-WebRequest -Uri $u -Method POST -Body $body -ContentType 'application/json; charset=utf-8' -UseBasicParsing -TimeoutSec 25; 'STATUS='+$r.StatusCode; $r.Content.Substring(0,[Math]::Min(400,$r.Content.Length)) } catch { $_.Exception.Message }"
) else (
  echo [!] logs\kakao_skill_url.txt missing
)
echo.
echo LOCAL fail -> RESTART_BOT.bat
echo PUBLIC fail -> restart cloudflared / update skill URL
pause
endlocal
