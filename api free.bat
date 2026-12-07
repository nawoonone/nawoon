@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

title 사주 API 무료 키 발급기
echo ==================================================
echo        사주 API 무료 키 자동 발급 스크립트
echo ==================================================
echo.

:: 1. 이메일 입력받기
set /p USER_EMAIL="API 키를 발급받을 이메일 주소를 입력하세요: "

if "%USER_EMAIL%"=="" (
    echo [오류] 이메일 주소가 입력되지 않았습니다.
    pause
    exit /b 1
)

echo.
echo [1/2] 키 발급 요청 중... (이메일: %USER_EMAIL%)

:: 2. curl을 이용한 POST 요청 및 응답 저장
:: -s: 진행바 숨김, -X POST: POST 방식, -H: 헤더 지정, -d: JSON 데이터
curl -s -X POST "https://saju-api.pages.dev/api/v1/keys/create" ^
  -H "Content-Type: application/json" ^
  -d "{\"email\": \"%USER_EMAIL%\"}" > response.json

:: 3. 응답 확인 및 API 키 추출 (findstr 활용)
:: 응답 JSON에서 "api_key" 필드의 값을 추출합니다.
for /f "tokens=2 delims=:" %%a in ('findstr /i "api_key" response.json') do (
    set "RAW_KEY=%%a"
)

:: 앞뒤 공백 및 따옴표 제거
set "API_KEY=!RAW_KEY: =!"
set "API_KEY=!API_KEY:"=!"
set "API_KEY=!API_KEY:,=!"

if "!API_KEY!"=="" (
    echo.
    echo [오류] API 키를 발급받지 못했습니다. 응답 내용을 확인하세요:
    type response.json
    echo.
    pause
    exit /b 1
)

:: 4. 결과 출력 및 파일 저장
echo.
echo ==================================================
echo ✅ 무료 API 키 발급 성공!
echo ==================================================
echo API 키: !API_KEY!
echo.
echo 이 키는 하루 100회까지 무료로 사용할 수 있으며, 다시 보여주지 않습니다.
echo.

:: 파일로 저장
(
    echo SAJU_API_KEY=!API_KEY!
    echo 발급 이메일: %USER_EMAIL%
    echo 발급 일시: %date% %time%
) > saju_api_key.txt

echo 발급된 키가 현재 폴더의 'saju_api_key.txt' 파일에 저장되었습니다.
echo.

:: 임시 파일 삭제
del response.json

pause