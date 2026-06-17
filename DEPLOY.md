# 🚀 大学数学智能辅导 — 本地运行 & 云部署指南

---

## 一、本地一键运行（VSCode）

### 每次打开项目的操作步骤（30秒）

```
1. VSCode 打开 D:\github\mathrag-tutor 文件夹
2. Ctrl+`  打开终端（已自动激活 venv）
3. 输入: streamlit run main.py
4. 浏览器打开 http://localhost:8501
```

### 第一次配置（只需一次）

```bash
# 创建虚拟环境
python -m venv venv

# 激活（Windows PowerShell）
.\venv\Scripts\Activate.ps1

# 安装依赖
pip install -r requirements.txt
```

### 一键启动脚本

Windows 用户双击 `start.bat` 即可启动：

```bat
@echo off
call .\venv\Scripts\activate.bat
streamlit run main.py
start http://localhost:8501
pause
```

---

## 二、发布到云服务器

### 方案 A：轻量应用服务器（推荐新手）

**阿里云 / 腾讯云轻量服务器，2核2G 起，约 40-60 元/月**

```bash
# 1. SSH 登录服务器
ssh root@你的服务器IP

# 2. 安装 Python
# 阿里云/CentOS:
yum install -y python3 python3-pip
# 腾讯云/Ubuntu:
apt install -y python3 python3-pip python3-venv

# 3. 上传项目（在本地执行）
scp -r D:\github\mathrag-tutor\ root@你的服务器IP:/opt/mathrag-tutor/

# 4. 回到服务器，安装依赖
cd /opt/mathrag-tutor
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 5. 后台运行（断开SSH也不停）
nohup streamlit run main.py --server.port 8501 --server.address 0.0.0.0 &

# 6. 浏览器访问
# http://你的服务器IP:8501
```

### 方案 B：Streamlit Community Cloud（免费，最简单）

```
1. git push 到 GitHub（Public 仓库）
2. 打开 share.streamlit.io
3. 点击 New app → 选择你的仓库
4. Main file path: main.py
5. 点部署 → 3分钟后即可访问
6. 访问地址: https://你的用户名-mathrag-tutor.streamlit.app
```

⚠️ **免费限制**：
- 一个工作区只能同时运行一个 app
- 如果无人访问会自动休眠（下次访问时唤醒需等几秒）

### 方案 C：Docker 镜像部署（专业方案）

创建 `Dockerfile`：

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 8501
CMD ["streamlit", "run", "main.py", "--server.address=0.0.0.0"]
```

```bash
# 构建并运行
docker build -t mathrag-tutor .
docker run -d -p 8501:8501 --name mathrag mathrag-tutor
```

### 方案 D：阿里云 SAE / 腾讯云 CloudBase（全托管）

这两家都有 Serverless 应用引擎，自动伸缩，按量付费：
- 阿里云 SAE：https://sae.console.aliyun.com
- 腾讯云 CloudBase Webify：https://console.cloud.tencent.com/webify

上传 Git 仓库后自动构建部署，和 Vercel/Netlify 体验类似。

---

## 三、生产环境注意事项

### 安全配置

```bash
# 运行时加认证（防止被陌生人刷）
streamlit run main.py \
  --server.address 0.0.0.0 \
  --server.port 8501 \
  --server.headless true \
  --browser.gatherUsageStats false
```

### 防火墙开放端口

```bash
# 阿里云/腾讯云控制台 → 安全组/防火墙 → 添加入站规则
协议: TCP
端口: 8501
来源: 0.0.0.0/0
```

### 域名 + HTTPS（可选）

```bash
# 使用 Nginx 反代 + Let's Encrypt
# 1. 安装 Nginx
apt install -y nginx certbot python3-certbot-nginx

# 2. 配置 Nginx
cat > /etc/nginx/sites-available/mathrag << 'EOF'
server {
    listen 80;
    server_name 你的域名;
    location / {
        proxy_pass http://127.0.0.1:8501;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
EOF

ln -s /etc/nginx/sites-available/mathrag /etc/nginx/sites-enabled/
nginx -t && systemctl reload nginx

# 3. 申请 SSL
certbot --nginx -d 你的域名
```

---

## 四、总结对比

| 方案 | 费用 | 难度 | 适合场景 |
|------|------|------|----------|
| 本地运行 | 免费 | ⭐ | 个人刷题 |
| Streamlit Cloud | 免费 | ⭐⭐ | Demo 展示 |
| 轻量服务器 | ~50元/月 | ⭐⭐⭐ | 小团队用 |
| Docker | 同上 | ⭐⭐⭐⭐ | 专业部署 |
| SAE/Webify | 按量 | ⭐⭐⭐ | 弹性伸缩 |
