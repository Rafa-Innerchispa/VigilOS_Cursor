@echo off
title VigilOS_Cursor - Tunel Cloudflare API (TriggerWare / temporal)
color 0E
echo =================================================================
echo   Tunel Cloudflare - SOLO backend API puerto 8001
echo   Garita :5175 y camaras :8081 NO se exponen por aqui
echo =================================================================
echo.
echo URL FIJA (recomendado — como AntiGravity):
echo   scripts\run_cloudflare_named_tunnel.bat
echo   .env: CLOUDFLARE_TUNNEL_TOKEN + VIGILOS_PUBLIC_URL=https://vigilos-api.pcdoctor.ai
echo.
echo URL TEMPORAL (cambia al cerrar):
echo   Este script — autotunnel.py actualiza VIGILOS_PUBLIC_URL en .env
echo =================================================================
echo.

set "PY=%~dp0..\backend\.venv\Scripts\python.exe"
if not exist "%PY%" (
  echo [ERROR] No se encontro backend\.venv. Ejecute preparar_entorno_cursor.bat
  pause
  exit /b 1
)

echo [+] Ejecutando autotunnel.py...
"%PY%" "%~dp0autotunnel.py"
pause
