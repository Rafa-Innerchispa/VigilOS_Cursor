@echo off

title VigilOS - Deploy BAND a Cloud Run (vigilos-backend)

color 0A

echo =================================================================

echo   Sube el backend VigilOS_Cursor a Cloud Run SIN cambiar la BD

echo   Servicio: vigilos-backend (misma URL .run.app)

echo   Anade rutas /agent/v1/* para BAND

echo =================================================================

echo.



where gcloud >nul 2>&1

if errorlevel 1 (

  echo [ERROR] Instale Google Cloud SDK y ejecute: gcloud auth login

  pause

  exit /b 1

)



set "ROOT=%~dp0.."

set "BAND_KEY="

if exist "%ROOT%\.env" (

  for /f "usebackq tokens=1,* delims==" %%a in ("%ROOT%\.env") do (

    if "%%a"=="BAND_API_KEY" set "BAND_KEY=%%b"

  )

)

set "BAND_KEY=%BAND_KEY:"=%"



cd /d "%ROOT%\backend"



echo [+] Desplegando... (5-15 min la primera vez)

if "%BAND_KEY%"=="" (

  echo [WARN] BAND_API_KEY vacia en .env - configurela despues en consola GCP

  gcloud run deploy vigilos-backend ^

    --source . ^

    --region us-central1 ^

    --project gen-lang-client-0762917046 ^

    --port 8000 ^

    --allow-unauthenticated ^

    --update-env-vars "BAND_AGENT_UUID=d153a736-baa6-459f-a7a3-948a2eb9b700,BAND_AGENT_HANDLE=@rafagye/ralphi-ia,VIGILOS_PUBLIC_URL=https://vigilos-backend-mpatabmcba-uc.a.run.app,BAND_COOKIE_SECURE=true"

) else (

  gcloud run deploy vigilos-backend ^

    --source . ^

    --region us-central1 ^

    --project gen-lang-client-0762917046 ^

    --port 8000 ^

    --allow-unauthenticated ^

    --update-env-vars "BAND_API_KEY=%BAND_KEY%,BAND_AGENT_UUID=d153a736-baa6-459f-a7a3-948a2eb9b700,BAND_AGENT_HANDLE=@rafagye/ralphi-ia,VIGILOS_PUBLIC_URL=https://vigilos-backend-mpatabmcba-uc.a.run.app,BAND_COOKIE_SECURE=true"

)



if errorlevel 1 (

  echo [ERROR] Deploy fallo

  pause

  exit /b 1

)



echo.

echo [OK] Pruebe en el navegador:

echo   https://vigilos-backend-mpatabmcba-uc.a.run.app/

echo   https://vigilos-backend-mpatabmcba-uc.a.run.app/docs

echo   https://vigilos-backend-mpatabmcba-uc.a.run.app/agent/v1/portal

echo     Login correo + contrasena (admin / juez / evaluador)

echo   https://vigilos-backend-mpatabmcba-uc.a.run.app/agent/v1/summary

echo     Solo API tecnica: header X-API-Key

echo.

pause

