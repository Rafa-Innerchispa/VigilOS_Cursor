' Inicia un .bat en segundo plano (sin ventana). Uso:
'   wscript start_hidden.vbs "scripts\run_backend_cursor.bat" "backend"
Set fso = CreateObject("Scripting.FileSystemObject")
Set sh = CreateObject("WScript.Shell")
scriptDir = fso.GetParentFolderName(WScript.ScriptFullName)
root = fso.GetParentFolderName(scriptDir)
batRel = WScript.Arguments(0)
logName = WScript.Arguments(1)
batFull = fso.BuildPath(root, batRel)
logDir = fso.BuildPath(root, "logs")
If Not fso.FolderExists(logDir) Then fso.CreateFolder logDir
logPath = fso.BuildPath(logDir, logName & ".log")
cmd = "cmd /c cd /d """ & root & """ && set VIGILOS_SILENT=1 && call """ & batFull & """ >> """ & logPath & """ 2>&1"
sh.Run cmd, 0, False
