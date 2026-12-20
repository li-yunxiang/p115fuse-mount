@echo off
rem ===== Edit here: 115 directory to mount, / = whole root =====
set TARGET_DIR=/servers/bj
rem ===== Drive letter to mount as, must not conflict =====
set MOUNT_POINT=Z:
rem ======================================================

cd /d "%~dp0"
set BACKGROUND=
if /i "%~1"=="background" set BACKGROUND=1

if defined BACKGROUND (
  rem Already running: do not start twice
  powershell -NoProfile -Command "if (Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*mount_subdir.py*' }) { exit 1 } else { exit 0 }"
  if errorlevel 1 exit /b 0
  rem No cookie yet: QR code cannot be seen in background, exit and log
  if not exist "%USERPROFILE%\.p115fuse\115-cookies.txt" goto :no_cookie
  for %%A in ("%USERPROFILE%\.p115fuse\115-cookies.txt") do if %%~zA==0 goto :no_cookie
)

if not exist ".venv\Scripts\python.exe" py -3 -m venv .venv
if not exist ".venv\Scripts\python.exe" goto :no_python
.venv\Scripts\python -c "import p115fuse" 2>nul
if errorlevel 1 .venv\Scripts\python -m pip install -i https://pypi.tuna.tsinghua.edu.cn/simple p115fuse
.venv\Scripts\python -c "import p115fuse" 2>nul
if errorlevel 1 goto :no_deps

if defined BACKGROUND (
  if not exist "%USERPROFILE%\.p115fuse" mkdir "%USERPROFILE%\.p115fuse"
  .venv\Scripts\python ..\mount_subdir.py >> "%USERPROFILE%\.p115fuse\mount.log" 2>&1
  exit /b %errorlevel%
)

echo Mounting 115 %TARGET_DIR% as %MOUNT_POINT%, first run shows QR code to scan
echo Close this window or Ctrl+C to unmount. Large copies pause at the end while uploading; wait for completion.
.venv\Scripts\python ..\mount_subdir.py
pause
exit /b

:no_cookie
if not exist "%USERPROFILE%\.p115fuse" mkdir "%USERPROFILE%\.p115fuse"
echo [%date% %time%] No login cookie yet, background start cancelled. Run start-windows.bat in foreground and scan first.>> "%USERPROFILE%\.p115fuse\mount.log"
exit /b 1

:no_python
echo Python not found. Install Python 3.13+ with "Add to PATH" checked, then run again.
if not defined BACKGROUND pause
exit /b 1

:no_deps
echo Dependencies or WinFsp not ready. Install WinFsp, reboot, then run again (install retries automatically).
if not defined BACKGROUND pause
exit /b 1
