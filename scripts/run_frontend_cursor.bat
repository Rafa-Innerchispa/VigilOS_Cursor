@echo off
setlocal EnableExtensions
title VigilOS_Cursor Frontend :5175

pushd "%~dp0..\frontend"
if errorlevel 1 (
  echo [ERROR] No se encuentra frontend
  pause
  exit /b 1
)

if not exist "node_modules\vite\package.json" (
  echo [ERROR] Falta node_modules. Ejecute: scripts\preparar_entorno_cursor.bat
  pause
  exit /b 1
)

set "VITE_API_BASE_URL=http://localhost:8001"

echo Frontend VigilOS_Cursor en http://localhost:5175
echo API: %VITE_API_BASE_URL%
echo.

call npm run dev -- --port 5175 --strictPort --host
echo.
echo Frontend detenido.
popd
if /I not "%VIGILOS_SILENT%"=="1" pause
