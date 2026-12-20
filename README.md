# 115 网盘挂载到本地目录（可读写）

把 115 网盘的某个目录（或整个根目录）挂载成 Linux 本地目录，
可以像普通文件夹一样 `ls` / `cp` / `cat`。写入的文件先落本地缓存，
关闭文件时自动上传到 115，`cp` 命令返回即上传完成。
> **Windows 用户**：不用 Docker，见 [windows/README.md](windows/README.md)，
> 装 WinFsp + Python 后双击 `windows\start-windows.bat` 扫码，
> 115 目录就挂成 Z 盘（已真机验证可用）。

## 决定挂哪个目录

改 `docker-compose.yml` 里的 `TARGET_DIR`，或启动时用环境变量传：

```bash
# 默认：挂整个 115 根目录
docker compose up -d

# 只挂指定目录，例如 115 里的 servers/bj
TARGET_DIR=/servers/bj docker compose up -d
```

也可以在同目录建一个 `.env` 文件写一行 `TARGET_DIR=/servers/bj`，
之后直接 `docker compose up -d` 就行。

本地挂载位置固定是 `./p115fuse/mount/115`，
打开它看到的就是 `TARGET_DIR` 那个目录里面的文件。

## 首次启动（扫码登录）

镜像已发布到 GitHub Container Registry，不用自己构建，直接拉取：

```bash
docker compose pull
docker compose up -d
docker logs -f p115fuse
```

想自己构建镜像的话用另一个 compose 文件：

```bash
docker compose -f docker-compose.build.yml up -d --build
docker logs -f p115fuse
```

目录不用手动建：`./p115fuse/config` 和 `./p115fuse/mount` 由 Docker
自动创建，挂载点 `./p115fuse/mount/115` 由脚本启动时自动创建。

日志里出二维码，用 115 App 扫码登录。扫完 `Ctrl+C` 只是退出看日志，
容器照常运行。Cookie 保存在 `./p115fuse/config/115-cookies.txt`，
不要删，删了要重新扫码。

## 验证

```bash
ls -la ./p115fuse/mount/115
echo test > ./p115fuse/mount/115/test.txt
cat ./p115fuse/mount/115/test.txt
```

## 注意

- 写入大文件时，本地缓存 `./p115fuse/config/cache` 会占同样大小的
  磁盘空间，上传完成后自动清理。
- 同名文件覆盖写入会替换 115 上的旧文件。
- Dockerfile 里 apt 用阿里云源、pip 用清华源（国内网络需要；
  国外网络可去掉换源那两处）。
- 宿主机挂载传播需要是 shared，否则容器里挂了宿主机看不到：
  `findmnt -T ./p115fuse/mount -o TARGET,PROPAGATION`
- 停止：`docker compose down`。不要直接递归删除挂载目录。
