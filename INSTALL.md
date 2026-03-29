# 🚀 快速安装指南

## 📋 前置要求

请确保您的系统已安装：
- **Docker Desktop** (推荐) 或 Docker + Docker Compose
- **Python 3.9+**
- **Git**

## 🛠️ 安装步骤

### 1. 检查环境
```bash
# 检查 Docker
docker --version
docker-compose --version  # 或 docker compose version

# 检查 Python
python --version
```

### 2. 启动基础服务
在项目根目录运行：

**Windows 用户:**
```bash
# 双击运行
start.bat

# 或命令行运行
.\start.bat
```

**Linux/Mac 用户:**
```bash
# 添加执行权限
chmod +x start.sh

# 运行脚本
./start.sh
```

### 3. 安装 Python 依赖

**创建虚拟环境（推荐）:**
```bash
# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

**直接安装（不推荐）:**
```bash
pip install -r requirements.txt
```

### 4. 启动应用
```bash
# 方式1：使用启动脚本（推荐）
python run.py

# 方式2：直接启动
python main.py

# 方式3：使用 uvicorn
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

## 🌐 访问地址

启动成功后访问：
- **主页**: http://localhost:8000
- **API 文档**: http://localhost:8000/docs  
- **健康检查**: http://localhost:8000/api/v1/health
- **Kibana**: http://localhost:5601

## 🧪 测试接口

### 健康检查
```bash
curl http://localhost:8000/api/v1/health
```

### 测试大模型
```bash
curl -X POST http://localhost:11434/api/generate \
  -H "Content-Type: application/json" \
  -d '{
    "model": "qwen2:7b",
    "prompt": "你好，请介绍一下你自己",
    "stream": false
  }'
```

### 流式诊断测试
```bash
curl -X POST http://localhost:8000/api/v1/diagnosis/sessions/test/stream \
  -H "Content-Type: application/json"
```

## 🔧 故障排除

### 常见问题

**1. Docker 启动失败**
```bash
# 检查 Docker 状态
docker info

# 重启 Docker Desktop
# Windows: 重启 Docker Desktop 应用
# Linux: sudo systemctl restart docker
```

**2. 端口被占用**
```bash
# 检查端口占用
netstat -tulpn | grep :8000

# 修改端口（在 main.py 中）
uvicorn main:app --port 8001
```

**3. Ollama 模型下载缓慢**
```bash
# 查看下载进度
docker-compose logs -f ollama

# 手动下载模型
docker exec -it ollama ollama pull qwen2:7b
```

**4. 内存不足**
```bash
# 使用更小的模型
docker exec -it ollama ollama pull qwen2:1.5b

# 调整 Docker 内存限制
# Docker Desktop -> Settings -> Resources -> Memory
```

**5. Python 依赖安装失败**
```bash
# 升级 pip
python -m pip install --upgrade pip

# 使用国内镜像
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

## 🛑 停止服务

```bash
# 停止 Python 应用
# 按 Ctrl+C

# 停止 Docker 服务
docker-compose down

# 清理所有数据（谨慎使用）
docker-compose down -v
```

## 📝 开发模式

```bash
# 启动热重载开发服务器
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# 启用调试模式
export DEBUG=true  # Linux/Mac
set DEBUG=true     # Windows

# 查看详细日志
export LOG_LEVEL=DEBUG
```

## 🆘 获取帮助

如遇问题，请：
1. 检查 Docker 和 Python 版本
2. 查看服务日志：`docker-compose logs`
3. 访问健康检查接口确认服务状态
4. 提交 GitHub Issue 寻求帮助

---
**💡 提示**: 首次启动需要下载大模型文件（约4GB），请确保网络连接稳定，耐心等待下载完成。