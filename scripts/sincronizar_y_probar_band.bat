@echo off
title VigilOS - Sincronizar datos y probar BAND
color 0B
cd /d "%~dp0.."

set "PY=%~dp0..\backend\.venv\Scripts\python.exe"
if not exist "%PY%" (
  echo [ERROR] Ejecute primero scripts\preparar_entorno_cursor.bat
  pause
  exit /b 1
)

echo [1/4] Comprobando backend local :8001...
curl.exe -s -m 3 "http://127.0.0.1:8001/health" >nul 2>&1
if errorlevel 1 (
  echo      Backend NO esta encendido. Abra iniciar_vigilos_cursor.bat y vuelva a ejecutar este script.
  pause
  exit /b 1
)
echo      Backend OK

echo.
echo [2/4] Sincronizando SQLite -^> Supabase...
set PYTHONPATH=%~dp0..\backend\src
"%PY%" "%~dp0push_local_to_supabase.py"
if errorlevel 1 (
  echo [WARN] Sync fallo. Pruebe con internet activo.
)

echo.
echo [3/4] Sync via API...
curl.exe -s -X POST "http://127.0.0.1:8001/api/v1/sync/run"
echo.

echo.
echo [4/4] Probando BAND en Google Cloud...
for /f "usebackq tokens=1,* delims==" %%a in ("%~dp0..\.env") do (
  if "%%a"=="BAND_API_KEY" set "BAND_KEY=%%b"
)
set "BAND_KEY=%BAND_KEY:"=%"
if "%BAND_KEY%"=="" (
  echo [ERROR] BAND_API_KEY vacia en .env
  pause
  exit /b 1
)
curl.exe -s -H "X-API-Key: %BAND_KEY%" "https://vigilos-backend-mpatabmcba-uc.a.run.app/agent/v1/summary"
echo.
echo.
echo Abra en el navegador (panel con su clave):
echo   https://vigilos-backend-mpatabmcba-uc.a.run.app/agent/v1/portal
echo.
pause
