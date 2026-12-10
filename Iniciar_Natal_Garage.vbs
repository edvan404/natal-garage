Set fso = CreateObject("Scripting.FileSystemObject")
Set shell = CreateObject("WScript.Shell")
shell.CurrentDirectory = fso.GetParentFolderName(WScript.ScriptFullName)
shell.Run """C:\Users\thaty\AppData\Local\Programs\Python\Python312\pythonw.exe"" server.py", 0, False
