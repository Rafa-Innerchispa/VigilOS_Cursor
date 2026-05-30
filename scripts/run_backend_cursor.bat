@echo off
setlocal EnableExtensions
title VigilOS_Cursor Backend :8001

pushd "%~dp0..\backend"
if errorlevel 1 (
  echo [ERROR] No se encuentra backend
  pause
  exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
  echo [ERROR] Falta venv. Ejecute: scripts\preparar_entorno_cursor.bat
  pause
  exit /b 1
)

set "PYTHONPATH=src"
set "PORT=8001"

echo Backend VigilOS_Cursor en http://localhost:%PORT%
echo Carpeta: %CD%
echo.

".venv\Scripts\python.exe" -m uvicorn main:app --host 0.0.0.0 --port %PORT%
echo.
echo Backend detenido.
popd
if /I not "%VIGILOS_SILENT%"=="1" pause
