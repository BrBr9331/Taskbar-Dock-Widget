' Keep lyric_dock.py running; restart it if the process exits.
' Launched hidden at logon via HKCU Run: wscript.exe watchdog.vbs
Set fso = CreateObject("Scripting.FileSystemObject")
Set sh = CreateObject("WScript.Shell")
dir = fso.GetParentFolderName(WScript.ScriptFullName)
script = dir & "\lyric_dock.py"
logFile = dir & "\watchdog.log"

pyw = ""
candidates = Array( _
  sh.ExpandEnvironmentStrings("%LOCALAPPDATA%") & "\Python\pythoncore-3.14-64\pythonw.exe", _
  sh.ExpandEnvironmentStrings("%LOCALAPPDATA%") & "\Python\pythoncore-3.13-64\pythonw.exe", _
  sh.ExpandEnvironmentStrings("%LOCALAPPDATA%") & "\Programs\Python\Python314\pythonw.exe", _
  sh.ExpandEnvironmentStrings("%LOCALAPPDATA%") & "\Programs\Python\Python313\pythonw.exe", _
  sh.ExpandEnvironmentStrings("%LOCALAPPDATA%") & "\Programs\Python\Python312\pythonw.exe", _
  "C:\Python314\pythonw.exe", "C:\Python313\pythonw.exe", "C:\Python312\pythonw.exe" _
)
For Each c In candidates
  If fso.FileExists(c) Then
    pyw = c
    Exit For
  End If
Next

If pyw = "" Then
  ' fallback: let Shell resolve pythonw on PATH
  pyw = "pythonw.exe"
End If

cmd = Chr(34) & pyw & Chr(34) & " " & Chr(34) & script & Chr(34) & " --wait 300 --watch"

Do
  rc = sh.Run(cmd, 0, True)
  On Error Resume Next
  Set f = fso.OpenTextFile(logFile, 8, True)
  If Err.Number = 0 Then
    f.WriteLine Now & " lyric_dock exited rc=" & rc & " pyw=" & pyw
    f.Close
  End If
  Err.Clear
  On Error GoTo 0
  WScript.Sleep 1500
Loop
