@echo off
title VigilOS_Cursor - Tunel Cloudflare NOMBRADO (URL fija)
color 0B
echo =================================================================
echo   Tunel NOMBRADO Cloudflare - URL estable (ej. vigilos-api.pcdoctor.ai)
echo   Apunta siempre a http://127.0.0.1:8001 — NO cambia al reiniciar
echo =================================================================
echo.
echo Requiere en .env:
echo   CLOUDFLARE_TUNNEL_TOKEN=tu_token_del_panel_Cloudflare
echo   VIGILOS_PUBLIC_URL=https://vigilos-api.pcdoctor.ai
echo.
echo En Cloudflare Zero Trust: Public Hostname -^> localhost:8001
echo =================================================================
echo.

if not exist "%~dp0..\.env" (
  echo [ERROR] Falta .env en la raiz del proyecto
  pause
  exit /b 1
)

for /f "usebackq tokens=1,* delims==" %%a in ("%~dp0..\.env") do (
  if "%%a"=="CLOUDFLARE_TUNNEL_TOKEN" set "CF_TOKEN=%%b"
)

set "CF_TOKEN=%CF_TOKEN:"=%"
set "CF_TOKEN=%CF_TOKEN: =%"

if "%CF_TOKEN%"=="" (
  echo [ERROR] CLOUDFLARE_TUNNEL_TOKEN vacio en .env
  echo Cree el tunel en dash.cloudflare.com y pegue el token.
  echo Para URL temporal use run_cloudflare_api_tunnel.bat en su lugar.
  pause
  exit /b 1
)

where cloudflared >nul 2>&1
if errorlevel 1 (
  echo Usando npx cloudflared...
  npx --yes cloudflared tunnel run --token %CF_TOKEN%
) else (
  cloudflared tunnel run --token %CF_TOKEN%
)

pause
