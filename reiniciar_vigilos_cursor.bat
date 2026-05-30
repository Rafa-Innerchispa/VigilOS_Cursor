@echo off
setlocal EnableExtensions
cd /d "%~dp0"
if errorlevel 1 (
  echo [ERROR] No se puede abrir la carpeta del proyecto
  pause
  exit /b 1
)

echo Reiniciando VigilOS_Cursor...
call "%~dp0scripts\detener_vigilos_cursor.bat" silent
ping 127.0.0.1 -n 4 >nul
call "%~dp0scripts\iniciar_vigilos_cursor.bat"
exit /b %ERRORLEVEL%
