@echo off
REM Uso: call lib_detener_puertos.bat 8001 5175 8081
:loop_ports
if "%~1"=="" goto :done
call :kill_port %1
shift
goto :loop_ports
:done
exit /b 0

:kill_port
set "PORT=%~1"
for /f "tokens=5" %%a in ('netstat -ano 2^>nul ^| findstr ":%PORT% " ^| findstr LISTENING') do (
  taskkill /PID %%a /F >nul 2>&1
)
exit /b 0
