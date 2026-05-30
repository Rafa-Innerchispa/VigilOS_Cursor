@echo off
cd /d "%~dp0"
call "%~dp0scripts\detener_vigilos_cursor.bat" %*
exit /b %ERRORLEVEL%
