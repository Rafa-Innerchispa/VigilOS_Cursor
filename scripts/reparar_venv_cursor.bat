@echo off
title Reparar venv VigilOS_Cursor
color 0E
pushd "%~dp0..\backend"
if errorlevel 1 exit /b 1

echo =================================================================
echo   Repara el venv cuando pip apunta a VigilOS_Cloud (ruta vieja)
echo =================================================================
echo.

if exist ".venv" (
  echo [+] Eliminando .venv corrupto...
  rmdir /s /q ".venv"
)

echo [+] Creando venv nuevo...
py -3 -m venv .venv 2>nul || python -m venv .venv
if not exist ".venv\Scripts\python.exe" (
  echo [ERROR] No se pudo crear venv. Instale Python 3.11+
  pause
  exit /b 1
)

echo [+] Instalando dependencias backend...
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r requirements.txt

popd
echo.
echo [OK] Listo. Ejecute iniciar_vigilos_cursor.bat
pause
