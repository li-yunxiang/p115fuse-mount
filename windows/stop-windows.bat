@echo off
rem Stop background mount: kill the python process running mount_subdir.py
echo Warning: if a copy to the Z drive is still in progress, wait for it
echo to finish first, otherwise the uploading file may be incomplete.
set /p CONFIRM=Stop the mount? Type Y and press Enter:
if /i not "%CONFIRM%"=="Y" exit /b 0
powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*mount_subdir.py*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"
echo Mount stopped, the Z drive should be gone.
pause
