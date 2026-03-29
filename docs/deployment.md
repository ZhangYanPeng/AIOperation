# 运维智能诊断系统部署指南

## 环境要求

### 开发环境
- Python 3.11+
- Docker & Docker Compose
- Git

### 生产环境
- Ubuntu 20.04+ / CentOS 8+
- Docker 20.10+
- Docker Compose 2.0+
- 最小 8GB RAM，推荐 16GB+
- 最小 4 核 CPU，推荐 8 核+
- 100GB+ 磁盘空间

## 快速开始

### 1. 克隆项目
```bash
git clone https://github.com/aioperation/ai-operation.git
cd ai-operation
```

### 2. 环境配置
```bash
# 复制环境配置文件
cp backend/.env.example backend/.env

# 编辑配置文件（根据实际情况修改）
vim backend/.env
```

### 3. 开发环境启动

#### 使用Docker Compose（推荐）
```bash
# 启动基础服务
docker-compose -f docker-compose.dev.yml up -d

# 等待服务启动完成（约2-3分钟）
docker-compose -f docker-compose.dev.yml logs -f

# 安装Python依赖
cd backend
pip install -r requirements.txt

# 启动后端服务
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

#### 本地环境启动
```bash
# 确保PostgreSQL、Redis等服务已启动
# 修改 .env 文件中的连接配置

cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 4. 验证安装
```bash
# 检查服务状态
curl http://localhost:8000/health

# 检查API文档
# 访问 http://localhost:8000/docs
```

## 生产环境部署

### 1. 服务器准备
```bash
# 安装Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# 安装Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/download/v2.20.0/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose
```

### 2. 配置环境变量
```bash
# 创建生产环境配置
cp backend/.env.example backend/.env.prod

# 修改关键配置
vim backend/.env.prod
```

重要配置项：
```bash
# 数据库配置
DATABASE_URL=postgresql+asyncpg://postgres:your_password@postgres:5432/ai_operation

# JWT密钥（必须修改）
JWT_SECRET_KEY=your-super-secret-jwt-key-change-in-production

# 调试模式（生产环境设为false）
DEBUG=false

# 日志级别
LOG_LEVEL=INFO

# API限流
API_MAX_REQUESTS_PER_MINUTE=1000
```

### 3. 启动生产服务
```bash
# 拉取最新镜像
docker-compose pull

# 启动所有服务
docker-compose up -d

# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f backend
```

### 4. 初始化数据
```bash
# 等待数据库启动完成
docker-compose exec postgres pg_isready -U postgres

# 数据库会自动初始化，包含默认用户：
# 管理员: admin / admin123
# 普通用户: user / user123
```

### 5. 配置反向代理（可选）

#### Nginx配置示例
```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://localhost:8080;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # WebSocket支持
    location /api/v1/ws/ {
        proxy_pass http://localhost:8080;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

## 服务管理

### 启动服务
```bash
docker-compose up -d
```

### 停止服务
```bash
docker-compose down
```

### 重启服务
```bash
docker-compose restart
```

### 查看日志
```bash
# 查看所有服务日志
docker-compose logs -f

# 查看特定服务日志
docker-compose logs -f backend
docker-compose logs -f postgres
```

### 更新服务
```bash
# 拉取最新代码
git pull

# 重新构建并启动
docker-compose up -d --build
```

## 数据备份与恢复

### 数据库备份
```bash
# 备份数据库
docker-compose exec postgres pg_dump -U postgres ai_operation > backup_$(date +%Y%m%d_%H%M%S).sql
```

### 数据库恢复
```bash
# 恢复数据库
docker-compose exec -T postgres psql -U postgres ai_operation < backup_file.sql
```

### 卷数据备份
```bash
# 备份Docker卷
docker run --rm -v ai_operation_postgres_data:/data -v $(pwd):/backup ubuntu tar czf /backup/postgres_backup.tar.gz -C /data .
```

## 监控与维护

### 服务健康检查
```bash
# 检查容器状态
docker-compose ps

# 检查容器健康状态
docker-compose exec backend curl -f http://localhost:8000/health
```

### 日志管理
```bash
# 限制日志大小
echo '{"log-driver":"json-file","log-opts":{"max-size":"10m","max-file":"3"}}' | sudo tee /etc/docker/daemon.json

# 重启Docker服务
sudo systemctl restart docker
```

### 性能监控
- 访问 http://localhost:9090 查看Prometheus监控（如果启用）
- 使用 `docker stats` 查看资源使用情况

## 故障排除

### 常见问题

#### 1. 服务启动失败
```bash
# 检查端口占用
netstat -tlnp | grep 8000

# 检查Docker日志
docker-compose logs backend
```

#### 2. 数据库连接失败
```bash
# 检查数据库服务状态
docker-compose exec postgres pg_isready -U postgres

# 检查数据库日志
docker-compose logs postgres
```

#### 3. 内存不足
```bash
# 检查内存使用
free -h
docker stats

# 调整服务配置
# 编辑 docker-compose.yml 中的内存限制
```

#### 4. 磁盘空间不足
```bash
# 检查磁盘使用
df -h

# 清理Docker镜像和容器
docker system prune -a
```

### 日志查看
```bash
# 查看应用日志
docker-compose logs -f backend

# 查看数据库日志
docker-compose logs -f postgres

# 查看系统日志
sudo journalctl -u docker.service -f
```

## 安全建议

### 1. 修改默认密码
- 修改数据库默认密码
- 修改JWT密钥
- 修改默认用户密码

### 2. 网络安全
- 配置防火墙，只开放必要端口
- 使用HTTPS (配置SSL证书)
- 限制数据库访问IP

### 3. 数据安全
- 定期备份数据
- 启用数据加密
- 监控访问日志

### 4. 系统安全
- 定期更新系统和Docker
- 使用非root用户运行容器
- 定期检查安全漏洞

## 扩展部署

### 负载均衡部署
```bash
# 启动多个后端实例
docker-compose up -d --scale backend=3

# 配置Nginx负载均衡
upstream backend {
    server localhost:8001;
    server localhost:8002;
    server localhost:8003;
}
```

### 集群部署
- 使用Docker Swarm或Kubernetes
- 配置分布式数据库
- 使用外部Redis集群
- 配置Kafka集群

## 支持与维护

- 查看项目文档: [GitHub Wiki](https://github.com/aioperation/ai-operation/wiki)
- 提交Issue: [GitHub Issues](https://github.com/aioperation/ai-operation/issues)
- 技术支持: dev@aioperation.com