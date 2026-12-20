' Background mount for 115 (no window). First scan: run start-windows.bat in foreground once.
Set sh = CreateObject("WScript.Shell")
sh.CurrentDirectory = CreateObject("Scripting.FileSystemObject").GetParentFolderName(WScript.ScriptFullName)
sh.Run "cmd /c start-windows.bat background", 0, False
