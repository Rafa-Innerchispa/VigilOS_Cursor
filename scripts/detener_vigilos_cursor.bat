@echo off
setlocal EnableExtensions
title Detener VigilOS_Cursor

pushd "%~dp0.."
if errorlevel 1 (
  echo [ERROR] No se puede acceder a la carpeta del proyecto
  pause
  exit /b 1
)

echo =================================================================
echo   DETENIENDO VigilOS_Cursor
echo =================================================================

taskkill /FI "WINDOWTITLE eq VigilOS_Cursor Backend*" /F >nul 2>&1
taskkill /FI "WINDOWTITLE eq VigilOS_Cursor Frontend*" /F >nul 2>&1
taskkill /FI "WINDOWTITLE eq VigilOS_Cursor Bridge*" /F >nul 2>&1

call "%~dp0lib_detener_puertos.bat" 8001 5175 8081

if /I "%~1"=="--todo" call "%~dp0lib_detener_puertos.bat" 8000 5173 8080

where docker >nul 2>&1
if not errorlevel 1 docker compose -f docker-compose.cursor.yml down >nul 2>&1

popd

echo.
echo Listo. Puertos Cursor liberados.
echo   Para arrancar: iniciar_vigilos_cursor.bat
echo =================================================================
if /I not "%~1"=="silent" pause
exit /b 0
