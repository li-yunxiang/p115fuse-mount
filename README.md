# p115fuse-mount：把 115 网盘挂载为本地目录（可读写）

把 115 网盘的**指定目录**（或整个根目录）挂载成 Linux 本地目录 /
Windows 盘符，像普通文件夹一样 `ls` / `cp` / 拖拽读写。
写入先落本地缓存，文件关闭时自动上传到 115，`cp` 返回即上传完成。

## 特点

- **只挂指定目录**：`TARGET_DIR=/servers/bj` 就只暴露这一个目录，
  不用把整个网盘挂出来；不设置则默认挂根目录。
- **可写入**：上游 p115fuse 只有只读，本项目补齐了写入
  （本地缓存 + 关闭时上传 + 同名覆盖替换）。
- **扫码登录，不吃 OAuth 额度**：走 115 客户端扫码/Cookie 登录，
  不走 115open 开放平台接口，没有接口访问额度上限的问题。
- **Linux + Windows 双平台**：Linux 用 Docker 一键部署（GHCR 现成镜像），
  Windows 用 WinFsp 挂成盘符（已真机验证）。
- **轻量单用途**：没有影音刮削、媒体库等附加功能，就做挂载一件事。

## 和同类工具的区别

| | p115fuse-mount | CloudDrive2 | LitePan | OpenList + rclone |
|---|---|---|---|---|
| 开源免费 | ✅ | ❌ 闭源收费 | ✅（Beta） | ✅ |
| 只挂指定子目录 | ✅ | ✅ | ✅ | ✅ |
| 可写入 | ✅ | ✅ | ✅ | ⚠️ 115 写入受限，多为只读 |
| 115 登录方式 | 扫码 Cookie | 115open OAuth（有额度上限） | 扫码 | Cookie |
| Windows 盘符 | ✅ WinFsp | ✅ | ⚠️ 需绕 Docker | ✅ WinFsp |
| Linux Docker 镜像 | ✅ GHCR 现成镜像 | ✅ | ✅ | ⚠️ 需自行组合 |

## 快速开始

**Linux（Docker）**：

```bash
git clone https://github.com/li-yunxiang/p115fuse-mount.git
cd p115fuse-mount
TARGET_DIR=/servers/bj docker compose up -d
docker logs -f p115fuse   # 扫码登录
ls ./p115fuse/mount/115
```

**Windows**：不用 Docker，见 [windows/README.md](windows/README.md)，
装 WinFsp + Python 后双击 `windows\start-windows.bat` 扫码，
115 目录就挂成 Z 盘。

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

## 免责声明

- 本项目是个人学习与自用工具，与 115 网盘官方无关，
  未获得其授权或认可。
- 本项目通过非官方接口访问 115 服务，可能违反其服务条款，
  账号存在被限制、封禁的风险；接口随时可能变更或失效，
  本项目不保证长期可用。
- 使用本项目即表示你自行承担全部风险：因使用本项目造成的
  账号异常、数据丢失或损坏、设备问题等，作者不承担任何责任。
- 请勿将本项目用于任何违反法律法规或 115 服务条款的用途；
  请合理控制请求频率，不要高并发刷接口。
- 本项目按「现状」提供，不附带任何明示或默示的担保。
