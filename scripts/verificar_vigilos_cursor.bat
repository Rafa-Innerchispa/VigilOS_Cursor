@echo off
setlocal EnableExtensions
title Verificar VigilOS_Cursor

set "ROOT=%~dp0.."
for %%I in ("%ROOT%") do set "ROOT=%%~fI"

echo =================================================================
echo   VERIFICACION VigilOS_Cursor
echo =================================================================

if exist "%ROOT%\.env" (echo [OK] .env) else (echo [FALTA] .env - ejecuta preparar_entorno_cursor.bat)
if exist "%ROOT%\backend\.venv\Scripts\python.exe" (echo [OK] Python venv) else (echo [FALTA] backend\.venv)
if exist "%ROOT%\frontend\node_modules" (echo [OK] node_modules) else (echo [FALTA] frontend\node_modules)

if exist "%ROOT%\backend\vigilos_cursor.db" (
  echo [OK] Base de datos local: backend\vigilos_cursor.db
) else (
  echo [--] BD aun no creada (normal la primera vez)
)

echo.
echo Puertos en uso:
netstat -ano | findstr ":8001 " | findstr LISTENING && echo   8001 backend EN USO || echo   8001 backend libre
netstat -ano | findstr ":5175 " | findstr LISTENING && echo   5175 frontend EN USO || echo   5175 frontend libre
netstat -ano | findstr ":8081 " | findstr LISTENING && echo   8081 bridge EN USO || echo   8081 bridge libre

echo.
echo Si 5175 esta libre: ejecute iniciar_vigilos_cursor.bat en la raiz del proyecto.
echo.
echo Probando backend...
powershell -NoProfile -Command "try { $r = Invoke-WebRequest -Uri 'http://127.0.0.1:8001/health' -UseBasicParsing -TimeoutSec 3; Write-Host '[OK] Backend responde:' $r.Content.Substring(0,[Math]::Min(120,$r.Content.Length)) } catch { Write-Host '[--] Backend no responde en 8001 (¿esta iniciado?)' }"

echo.
echo Diagnostico completo (Supabase + bridge + AIML)...
powershell -NoProfile -Command "try { $d = Invoke-RestMethod -Uri 'http://127.0.0.1:8001/api/v1/sistema/diagnostico' -TimeoutSec 15; if ($d.supabase.conectada) { Write-Host '[OK] Supabase conectada' } else { Write-Host '[!!] Supabase:' ($d.supabase.error -join ' no configurada') }; if ($d.bridge.activo) { Write-Host '[OK] Bridge Hikvision activo' } else { Write-Host '[!!] Bridge:' $d.bridge.error }; if ($d.aiml.aiml_api_key) { Write-Host '[OK] AIML_API_KEY presente (ahorro:' $d.aiml.ahorro_creditos ')'} else { Write-Host '[!!] Falta AIML_API_KEY' }; foreach ($rec in $d.recomendaciones) { Write-Host '  ->' $rec } } catch { Write-Host '[--] Diagnostico no disponible (inicie backend)' }"

echo.
echo Validacion backend (validar_sistema.py)...
if exist "%ROOT%\backend\.venv\Scripts\python.exe" (
  pushd "%ROOT%\backend"
  set PYTHONPATH=src
  .venv\Scripts\python.exe validar_sistema.py
  popd
) else (
  echo [--] Ejecute preparar_entorno_cursor.bat primero
)

echo.
echo Abre en el navegador:
echo   http://localhost:5175
echo En login, elige API **Local (8001)** si ves opcion Nube.
echo.
pause
