@echo off
setlocal EnableExtensions
title VigilOS_Cursor Bridge :8081

pushd "%~dp0.."
if errorlevel 1 (
  echo [ERROR] No se encuentra raiz del proyecto
  pause
  exit /b 1
)

set "ROOT=%CD%"
set "PORT=8081"
set "PY=%ROOT%\backend\.venv\Scripts\python.exe"

if exist "%ROOT%\.env" (
  for /f "usebackq tokens=1,* delims==" %%A in (`type "%ROOT%\.env" ^| findstr /R "^HIK_"`) do (
    set "%%A"
  )
)

echo =================================================================
echo   Bridge Hikvision - VigilOS_Cursor
echo   URL: http://localhost:%PORT%/health
echo   Cam LPR: %HIK_CAM_IP%   Puerta: %HIK_DOOR_IP%   User: %HIK_USER%
echo =================================================================
echo.
echo NOTA: Python local (no Docker) para IPs 192.168.x.x
echo.

if not exist "%PY%" (
  echo [ERROR] Falta backend\.venv - ejecute scripts\reparar_venv_cursor.bat
  popd
  pause
  exit /b 1
)

"%PY%" -c "import httpx, fastapi, uvicorn" >nul 2>&1
if errorlevel 1 (
  echo [+] Instalando dependencias bridge...
  "%PY%" -m pip install -q -r "%ROOT%\bridge\requirements.txt"
  if errorlevel 1 (
    echo [ERROR] pip fallo. Ejecute: scripts\reparar_venv_cursor.bat
    popd
    pause
    exit /b 1
  )
) else (
  echo [+] Dependencias bridge OK
)

pushd "%ROOT%\bridge"
"%PY%" -m uvicorn main:app --host 127.0.0.1 --port %PORT%
popd
popd
if /I not "%VIGILOS_SILENT%"=="1" pause
