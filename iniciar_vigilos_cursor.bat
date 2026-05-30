@echo off
cd /d "%~dp0"
REM Modo debug = ventana con mensaje LISTO. Sin argumentos = igual (visible).
call "%~dp0scripts\iniciar_vigilos_cursor.bat" debug %*
exit /b %ERRORLEVEL%
