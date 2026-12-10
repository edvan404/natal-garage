Set fso = CreateObject("Scripting.FileSystemObject")
Set service = GetObject("winmgmts:\\.\root\cimv2")

baseDir = fso.GetParentFolderName(WScript.ScriptFullName)
pidFile = baseDir & "\server.pid"

If fso.FileExists(pidFile) Then
    Set ts = fso.OpenTextFile(pidFile, 1)
    If Not ts.AtEndOfStream Then
        targetPid = Trim(ts.ReadAll)
    End If
    ts.Close

    If IsNumeric(targetPid) And targetPid <> "" Then
        Set procs = service.ExecQuery("SELECT ProcessId FROM Win32_Process WHERE ProcessId = " & targetPid)
        For Each proc In procs
            proc.Terminate()
        Next
    End If

    On Error Resume Next
    fso.DeleteFile pidFile, True
    On Error GoTo 0
End If

Set allPython = service.ExecQuery("SELECT ProcessId, CommandLine FROM Win32_Process WHERE Name LIKE 'python%'")
For Each proc In allPython
    If Not IsNull(proc.CommandLine) Then
        If InStr(1, proc.CommandLine, "server.py", 1) > 0 Then
            proc.Terminate()
        End If
    End If
Next
