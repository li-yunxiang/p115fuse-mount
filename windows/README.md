# Windows 版使用说明

把 115 网盘的某个目录（或整个根目录）挂载成 Windows 盘符，
在资源管理器里像普通硬盘一样读写。写入先落本地缓存，
文件关闭时自动上传到 115。

## 前置条件（装一次）

1. **WinFsp**（Windows 的 FUSE 驱动）：https://winfsp.dev/rel/
   下载安装包一路下一步即可。
2. **Python 3.13 或更新**：https://www.python.org/downloads/
   安装时勾选 "Add python.exe to PATH"。

## 使用

1. 下载本仓库（Code → Download ZIP），解压。
2. 用记事本打开 `windows\start-windows.bat`，改两处：
   - `TARGET_DIR`：要挂的 115 目录，例如 `/servers/bj`；
     写 `/` 表示挂整个根目录。
   - `MOUNT_POINT`：挂成哪个盘符，默认 `Z:`，别和已有盘符冲突。
3. 双击 `windows\start-windows.bat`。首次运行自动装依赖，然后出二维码，
   用 115 App 扫码确认登录。
4. 打开资源管理器，`Z:` 盘就是 115 的那个目录。
5. 卸载：关闭那个黑色窗口，或在窗口里按 Ctrl+C。

Cookie 和写入缓存保存在 `%USERPROFILE%\.p115fuse\`，
Cookie 不要删，删了要重新扫码。

## 后台运行（无窗口）

**首次必须先前台扫码**：双击 `start-windows.bat`，扫码确认登录、
Z 盘出现后关掉窗口。Cookie 保存好之后，后续就可以后台运行：

- 启动：双击 `start-background.vbs`，无窗口，Z 盘直接出现。
- 确认在运行：资源管理器里 Z 盘能打开；或 PowerShell 跑
  `Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*mount_subdir.py*' }`，
  有输出就是在跑。
- 停止：双击 `stop-windows.bat`，Z 盘消失。
- 开机自动挂载：`Win+R` 输入 `shell:startup`，把
  `start-background.vbs` 的快捷方式放进打开的文件夹。

后台运行的日志写在 `%USERPROFILE%\.p115fuse\mount.log`。
双击 vbs 后约 30 秒 Z 盘还没出现，多半是 Cookie 过期要重新扫码
（后台看不到二维码）或启动报错：先双击 `stop-windows.bat`，
再用 `start-windows.bat` 前台跑一次，扫码/看报错后切回后台。
重复双击 vbs 不会重复启动，已经在跑时它会自动退出。

## 注意

- 前台运行时窗口开着挂载才存在，关窗口即卸载；后台运行时没有窗口，
  用 `stop-windows.bat` 停止。关机后盘符消失，重新双击 vbs 即可。
- 正在往盘符复制文件、进度还没走完时不要停止挂载或关机，
  那段时间是在上传，强行停掉文件可能没传完。
- 写入大文件时本地缓存占同样大小磁盘，上传完自动清理。
- 同名文件覆盖写入会替换 115 上的旧文件。
- Windows 版用 `os_windows` 设备类型扫码登录，和 Linux 版的 `os_linux` 是两个独立登录位，不会顶掉服务器上已挂载的 Cookie。
- 本版已于 2026-12-20 真机验证可用（WinFsp + mfusepy，
  挂载为 Z 盘，资源管理器可正常读写）。首次打开文件夹要向 115
  请求目录列表，慢几秒正常，打开过一次后有缓存会快些。
- 启动脚本会自动检查依赖：上次装一半中断，重新双击会重试安装，
  不用手动删 `.venv`。复制大文件到盘符时，进度最后会停一会儿，
  那是在上传，等它完成再关窗口。
