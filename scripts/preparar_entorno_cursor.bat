@echo off
setlocal EnableExtensions
title Preparar VigilOS_Cursor

pushd "%~dp0.."
if errorlevel 1 (
  echo [ERROR] No se puede acceder al proyecto
  pause
  exit /b 1
)

echo =================================================================
echo   PREPARAR ENTORNO - VigilOS_Cursor
echo =================================================================
echo Raiz: %CD%
echo.

if not exist ".env" goto crear_env
echo [+] .env ya existe
goto despues_env

:crear_env
echo [+] Creando .env desde .env.cursor.example
copy /Y ".env.cursor.example" ".env" >nul

:despues_env
if exist "backend\.venv\Scripts\python.exe" (
  backend\.venv\Scripts\python.exe scripts\completar_env.py
) else (
  py -3 scripts\completar_env.py 2>nul
)
findstr /B /C:"DATABASE_URL=" ".env" >nul 2>&1
if errorlevel 1 goto add_db_url
goto despues_db

:add_db_url
echo [+] Anadiendo DATABASE_URL local a .env
echo.>> ".env"
echo DATABASE_URL=sqlite:///./vigilos_cursor.db>> ".env"
echo VIGILOS_LINE=cursor>> ".env"

:despues_db
pushd backend
if exist ".venv\Scripts\python.exe" goto venv_ok
echo [+] Creando venv Python
py -3 -m venv .venv 2>nul || python -m venv .venv
if exist requirements.txt call .venv\Scripts\python.exe -m pip install -r requirements.txt
goto venv_done
:venv_ok
echo [+] venv Python OK
call .venv\Scripts\python.exe -m pip install -q tzdata>=2024.1 2>nul
:venv_done
popd

pushd frontend
if exist "node_modules\vite\package.json" goto npm_ok
echo [+] npm install - puede tardar unos minutos
call npm install
goto npm_done
:npm_ok
echo [+] node_modules OK
:npm_done
popd

popd
echo.
echo Listo. Ejecute: iniciar_vigilos_cursor.bat
echo.
if /I not "%~1"=="silent" pause
exit /b 0
