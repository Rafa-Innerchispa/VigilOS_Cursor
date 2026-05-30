@echo off
setlocal EnableExtensions EnableDelayedExpansion
title VigilOS_Cursor Launcher

REM Modo normal = sin ventanas (VBS). Modo debug = ventanas CMD visibles.
if /I not "%~1"=="debug" (
  wscript.exe "%~dp0iniciar_vigilos_cursor.vbs"
  exit /b %ERRORLEVEL%
)

pushd "%~dp0.."
if errorlevel 1 (
  echo [ERROR] Ruta del proyecto no accesible
  pause
  exit /b 1
)
set "ROOT=%CD%"

set "BACKEND_PORT=8001"
set "FRONTEND_PORT=5175"
set "BRIDGE_PORT=8081"

echo =================================================================
echo   VIGILOS_CURSOR - Inicio automatico
echo   Raiz: %ROOT%
echo   Puertos %BACKEND_PORT% / %FRONTEND_PORT% / bridge %BRIDGE_PORT%
echo   (Antigravity usa 8000 / 5173 / 8080 — no mezclar con esta linea)
echo =================================================================
echo.

netstat -ano | findstr ":5173 " | findstr LISTENING >nul 2>&1
if not errorlevel 1 (
  echo [AVISO] Puerto 5173 en uso ^(probable VigilOS Antigravity^). Cierre el otro proyecto o use detener_vigilos_cursor.bat --todo
  echo.
)

call "%ROOT%\scripts\detener_vigilos_cursor.bat" silent
ping 127.0.0.1 -n 3 >nul

if not exist "%ROOT%\.env" call "%ROOT%\scripts\preparar_entorno_cursor.bat" silent
if not exist "%ROOT%\backend\.venv\Scripts\python.exe" call "%ROOT%\scripts\preparar_entorno_cursor.bat" silent
if not exist "%ROOT%\frontend\node_modules\vite\package.json" call "%ROOT%\scripts\preparar_entorno_cursor.bat" silent

echo [1/3] Backend :%BACKEND_PORT%
start "VigilOS_Cursor Backend" /D "%ROOT%" cmd /k call scripts\run_backend_cursor.bat

echo Esperando backend (hasta 60 s)...
set /a _w=0
:wait_backend
curl -sf "http://127.0.0.1:%BACKEND_PORT%/health" >nul 2>&1
if not errorlevel 1 goto backend_ok
powershell -NoProfile -Command "try{(Invoke-WebRequest -Uri 'http://127.0.0.1:%BACKEND_PORT%/health' -UseBasicParsing -TimeoutSec 2).StatusCode; exit 0}catch{exit 1}" >nul 2>&1
if not errorlevel 1 goto backend_ok
set /a _w+=1
if !_w! geq 60 goto backend_fail
ping 127.0.0.1 -n 2 >nul
goto wait_backend

:backend_fail
echo [ERROR] Backend no respondio. Vea la ventana "VigilOS_Cursor Backend".
pause
popd
exit /b 1

:backend_ok
echo [OK] Backend activo

echo [2/3] Frontend :%FRONTEND_PORT%
start "VigilOS_Cursor Frontend" /D "%ROOT%" cmd /k call scripts\run_frontend_cursor.bat

echo Esperando frontend...
set /a _w=0
:wait_front
netstat -ano | findstr ":%FRONTEND_PORT% " | findstr LISTENING >nul 2>&1
if not errorlevel 1 goto front_ok
set /a _w+=1
if !_w! geq 45 goto front_fail
ping 127.0.0.1 -n 2 >nul
goto wait_front

:front_fail
echo [ERROR] Frontend no abrio. Vea la ventana "VigilOS_Cursor Frontend".
pause
popd
exit /b 1

:front_ok
echo [OK] Frontend activo

if exist "%ROOT%\bridge\main.py" (
  echo [3/3] Bridge Hikvision :%BRIDGE_PORT% ^(Python local^)
  start "VigilOS_Cursor Bridge" /D "%ROOT%" cmd /k call scripts\run_bridge_cursor.bat
) else (
  echo [3/3] Bridge omitido - falta bridge\main.py
)

:after_bridge
ping 127.0.0.1 -n 2 >nul
start "" "http://localhost:%FRONTEND_PORT%"

echo.
echo =================================================================
echo   LISTO      http://localhost:%FRONTEND_PORT%
echo   Backend    http://localhost:%BACKEND_PORT%/health
echo   Bridge     http://localhost:%BRIDGE_PORT%/health
echo =================================================================
popd
if /I not "%~1"=="silent" pause
exit /b 0
