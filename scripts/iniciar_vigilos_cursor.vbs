' Arranque VigilOS_Cursor sin ventanas CMD (servicios en segundo plano)
Option Explicit
Dim fso, sh, root, scriptDir, w, ok, frontOk

Set fso = CreateObject("Scripting.FileSystemObject")
Set sh = CreateObject("WScript.Shell")
scriptDir = fso.GetParentFolderName(WScript.ScriptFullName)
root = fso.GetParentFolderName(scriptDir)
sh.CurrentDirectory = root

' Detener instancias previas
sh.Run "cmd /c """ & fso.BuildPath(root, "scripts\detener_vigilos_cursor.bat") & """ silent", 0, True
WScript.Sleep 2500

If Not fso.FileExists(fso.BuildPath(root, ".env")) Then
  sh.Run "cmd /c """ & fso.BuildPath(root, "scripts\preparar_entorno_cursor.bat") & """ silent", 0, True
End If
If Not fso.FileExists(fso.BuildPath(root, "backend\.venv\Scripts\python.exe")) Then
  sh.Run "cmd /c """ & fso.BuildPath(root, "scripts\preparar_entorno_cursor.bat") & """ silent", 0, True
End If

Dim starter
starter = fso.BuildPath(scriptDir, "start_hidden.vbs")

' Backend, frontend, bridge
sh.Run "wscript.exe """ & starter & """ scripts\run_backend_cursor.bat backend", 0, False
WScript.Sleep 1500
sh.Run "wscript.exe """ & starter & """ scripts\run_frontend_cursor.bat frontend", 0, False
If fso.FileExists(fso.BuildPath(root, "bridge\main.py")) Then
  sh.Run "wscript.exe """ & starter & """ scripts\run_bridge_cursor.bat bridge", 0, False
End If

ok = False
For w = 1 To 60
  If HttpOk("http://127.0.0.1:8001/health") Then
    ok = True
    Exit For
  End If
  WScript.Sleep 1000
Next

If Not ok Then
  MsgBox "El backend no respondió en el puerto 8001." & vbCrLf & vbCrLf & _
    "Revise el log:" & vbCrLf & root & "\logs\backend.log", vbCritical, "VigilOS_Cursor"
  WScript.Quit 1
End If

frontOk = False
For w = 1 To 45
  If PortListening(5175) Then
    frontOk = True
    Exit For
  End If
  WScript.Sleep 1000
Next

If Not frontOk Then
  MsgBox "El frontend no abrió en el puerto 5175." & vbCrLf & vbCrLf & _
    "Revise:" & vbCrLf & root & "\logs\frontend.log", vbCritical, "VigilOS_Cursor"
  WScript.Quit 1
End If

sh.Run "http://localhost:5175", 1, False

MsgBox "VigilOS_Cursor está en marcha." & vbCrLf & vbCrLf & _
  "App: http://localhost:5175" & vbCrLf & _
  "Backend: http://localhost:8001/health" & vbCrLf & _
  "Bridge: http://localhost:8081/health" & vbCrLf & vbCrLf & _
  "Logs: carpeta logs\" & vbCrLf & _
  "Para apagar: doble clic en apagar_vigilos_cursor.bat" & vbCrLf & _
  "(Cerrar ventanas CMD no es necesario; no hay ventanas abiertas.)", _
  vbInformation, "VigilOS_Cursor"

Function HttpOk(url)
  On Error Resume Next
  Dim xhr
  Set xhr = CreateObject("MSXML2.ServerXMLHTTP.6.0")
  xhr.Open "GET", url, False
  xhr.setTimeouts 3000, 3000, 3000, 5000
  xhr.Send
  HttpOk = (xhr.Status = 200)
  On Error GoTo 0
End Function

Function PortListening(port)
  On Error Resume Next
  Dim wmi, items, item, text
  Set wmi = GetObject("winmgmts:\\.\root\cimv2")
  Set items = wmi.ExecQuery("SELECT * FROM Win32_Process WHERE Name='node.exe' OR Name='python.exe'")
  PortListening = False
  Dim sh2, out
  Set sh2 = CreateObject("WScript.Shell")
  out = sh2.Exec("cmd /c netstat -ano | findstr :" & port & " | findstr LISTENING")
  Do While out.Status = 0
    WScript.Sleep 100
  Loop
  text = out.StdOut.ReadAll
  PortListening = (Len(Trim(text)) > 0)
  On Error GoTo 0
End Function
