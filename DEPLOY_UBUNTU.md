# CapCut Mate 生产环境部署文档 (Ubuntu 24.04)

本文档指导如何在 Ubuntu 24.04 服务器上部署 CapCut Mate 服务，使用 `uv` 管理 Python 环境，并使用 `Caddy` 作为反向代理。

## ⚠️ 重要限制说明

**CapCut Mate 的“自动导出视频”功能依赖 Windows UI 自动化，因此在 Linux 环境下不可用。**

在 Ubuntu 上部署时：
- ✅ **可用功能**: 创建草稿、生成草稿数据、管理素材、API 接口响应。
- ❌ **不可用功能**: `gen_video` (自动导出视频)。该接口会返回错误提示“视频生成功能仅在Windows系统上可用”。

如果您需要导出视频，请参考 `DEPLOY.md` 在 Windows 环境下部署。

---

## 1. 环境准备

### 1.1 更新系统与安装基础工具

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y git curl
```

### 1.2 安装 uv (Python 包管理器)

推荐使用官方脚本安装 `uv`：

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
source $HOME/.cargo/env
```

### 1.3 安装 Caddy (Web 服务器)

```bash
sudo apt install -y debian-keyring debian-archive-keyring apt-transport-https
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' | sudo gpg --dearmor -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' | sudo tee /etc/apt/sources.list.d/caddy-stable.list
sudo apt update
sudo apt install caddy
```

### 1.4 安装 FFmpeg (必须)

项目依赖 `ffprobe` 来分析媒体文件时长。

```bash
sudo apt install -y ffmpeg
```

验证安装：
```bash
ffprobe -version
```
*注：虽然项目 `tools/` 目录下包含 Windows 版的 ffprobe，但在 Linux 上推荐直接使用系统安装的版本。如果您必须使用项目内置版本，请下载 Linux 版的 `ffprobe` 二进制文件替换到 `tools/ffprobe` 并赋予执行权限。*

---

## 2. 部署应用

### 2.1 获取代码

假设我们将代码部署在 `/opt/capcut-mate` 目录（或者用户的主目录，这里以 `/opt` 为例，需要 sudo 权限，建议根据实际情况调整）：

```bash
# 切换到部署目录 (示例使用当前用户的主目录)
cd ~
git clone https://gitee.com/archer_zx/capcut-mate.git
cd capcut-mate

```

### 2.2 配置 Python 环境

使用 `uv` 创建虚拟环境并同步依赖：

```bash
# 安装依赖
# 注意：在 Linux 下会自动跳过 windows 专用的 uiautomation 库
uv sync
```

### 2.3 验证运行

尝试启动服务以确保环境正常：

```bash
# 使用 uv 运行 uvicorn
uv run uvicorn main:app --host 0.0.0.0 --port 30000
```

如果有日志输出且无报错，按 `Ctrl+C` 停止服务。

---

## 3. 配置 Systemd 守护进程

为了让服务在后台运行并开机自启，我们需要创建一个 systemd 服务文件。

### 3.1 创建服务文件

```bash
sudo vim /etc/systemd/system/capcut-mate.service
```

写入以下内容（**请修改 `User` 和 `WorkingDirectory` 为实际值**）：

```ini
[Unit]
Description=CapCut Mate API Service
After=network.target

[Service]
# 修改为你的实际用户名
User=ubuntu
Group=www-data

# 修改为项目实际路径
WorkingDirectory=/var/www/capcut-mate
# 指向虚拟环境中的 uvicorn
Environment="PATH=/var/www/capcut-mate/.venv/bin"
EnvironmentFile=/var/www/capcut-mate/.env
ExecStart=/var/www/capcut-mate/.venv/bin/uvicorn main:app --host 127.0.0.1 --port 30000 --workers 4 --log-level info

# 👇 关键：指定日志输出路径
StandardOutput=append:/var/www/capcut-mate/logs/app.log
StandardError=append:/var/www/capcut-mate/logs/error.log


Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

### 3.2 启动服务

```bash
# 重载配置
sudo systemctl daemon-reload

# 启动服务
sudo systemctl start capcut-mate

# 设置开机自启
sudo systemctl enable capcut-mate

# 查看状态
sudo systemctl status capcut-mate
```

---

## 4. 配置 Caddy 反向代理

配置 Caddy 将域名 `capcuthelper.dongshangai.com` 转发到本地 30000 端口，并自动管理 SSL 证书。

### 4.1 编辑 Caddyfile

你可以直接使用项目根目录下的 `Caddyfile`，或者手动编辑 `/etc/caddy/Caddyfile`。

```bash
sudo vim /etc/caddy/Caddyfile
```

在文件末尾添加（或替换原有内容）：

```caddy
capcuthelper.dongshangai.com {
    # 1. 静态文件服务：处理 /output/* 开头的请求
    handle /output/* {
        # 设置网站根目录为项目所在目录
        root * /var/www/capcut-mate
        # 开启文件服务
        file_server
    }

    # 2. API 反向代理：处理其他所有请求
    handle {
        reverse_proxy localhost:30000
    }

    # 启用压缩 (可选)
    encode gzip

    # 日志 (可选)
    log {
        output file /var/log/caddy/capcut-mate.log
    }
}
```

### 4.2 验证与重启
1. 格式化并校验配置：
   ```bash
   sudo caddy fmt --overwrite /etc/caddy/Caddyfile
   sudo caddy validate --config /etc/caddy/Caddyfile
   ```
2. 重载配置（无需停止服务）：
   ```bash
   sudo systemctl reload caddy
   ```

现在，你可以通过 `https://capcuthelper.dongshangai.com/docs` 访问 API 文档。

---

## 5. 维护与更新

### 查看日志

```bash
# 查看服务日志
journalctl -u capcut-mate -f

# 查看 Caddy 访问日志
tail -f /var/log/caddy/capcut-mate.log
```

### 更新代码

```bash
cd /home/ubuntu/capcut-mate
git pull
uv sync
sudo systemctl restart capcut-mate
```

---

## 6. 配置定时清理任务

为了防止服务器磁盘被过期的草稿占满，建议配置 cron 定时任务，每小时运行一次清理脚本，自动删除超过 48 小时的草稿。

### 6.1 编辑 Crontab

```bash
crontab -e
```

### 6.2 添加定时任务

在打开的编辑器末尾添加以下行（请根据实际部署路径调整）：

```bash
# 每小时运行一次清理脚本
0 * * * * /var/www/capcut-mate/.venv/bin/python /var/www/capcut-mate/scripts/cleanup_drafts.py >> /var/www/capcut-mate/scripts/cleanup_cron.log 2>&1
```

### 6.3 验证

保存退出后，cron 会自动加载新任务。你可以通过以下命令确认：

```bash
crontab -l
```

脚本运行日志将保存在 `scripts/cleanup.log` (脚本内部逻辑) 和 `scripts/cleanup_cron.log` (cron执行日志) 中。
