# Ejecutar una vez como usuario normal (crea tarea al iniciar sesion)
$ErrorActionPreference = "Stop"
$Root = Split-Path $PSScriptRoot -Parent
$Bat = Join-Path (Split-Path $PSScriptRoot -Parent) "iniciar_vigilos_cursor.bat"
$TaskName = "VigilOS_Cursor_AutoStart"

if (-not (Test-Path $Bat)) {
  throw "No se encuentra $Bat"
}

$Action = New-ScheduledTaskAction -Execute $Bat -WorkingDirectory (Split-Path $Bat -Parent)
$Trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$Settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable

Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger -Settings $Settings -Force | Out-Null

Write-Host "Tarea registrada: $TaskName"
Write-Host "Al iniciar sesion en Windows se ejecutara: $Bat"
Write-Host "Para quitar: Unregister-ScheduledTask -TaskName $TaskName -Confirm:`$false"
