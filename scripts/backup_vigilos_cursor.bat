@echo off
setlocal EnableExtensions
title Backup BD VigilOS_Cursor

set "ROOT=%~dp0.."
for %%I in ("%ROOT%") do set "ROOT=%%~fI"

set "DB=%ROOT%\backend\vigilos_cursor.db"
set "DEST=%ROOT%\backups"
set "STAMP=%date:~-4,4%%date:~-10,2%%date:~-7,2%_%time:~0,2%%time:~3,2%%time:~6,2%"
set "STAMP=%STAMP: =0%"

if not exist "%DEST%" mkdir "%DEST%"

if not exist "%DB%" (
  echo [!] Aun no existe la base de datos: %DB%
  echo     Abre el sistema una vez y vuelve a ejecutar este backup.
  pause
  exit /b 1
)

set "OUT=%DEST%\vigilos_cursor_%STAMP%.db"
copy /Y "%DB%" "%OUT%" >nul
if errorlevel 1 (
  echo [ERROR] No se pudo copiar la BD
  pause
  exit /b 1
)

echo [OK] Copia guardada en:
echo   %OUT%
echo.
dir /O-D "%DEST%\vigilos_cursor_*.db" 2>nul | more +5
pause
