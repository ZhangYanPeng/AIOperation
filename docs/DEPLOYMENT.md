# 部署指南

## 目录
- [系统要求](#系统要求)
- [部署方式](#部署方式)
- [详细部署步骤](#详细部署步骤)
- [配置说明](#配置说明)
- [服务管理](#服务管理)
- [数据备份与恢复](#数据备份与恢复)
- [安全加固](#安全加固)
- [性能优化](#性能优化)

---

## 系统要求

### 最小配置

- **操作系统**: Linux (推荐 Ubuntu 20.04+, CentOS 8+)
- **CPU**: 2核
- **内存**: 4GB
- **磁盘**: 20GB可用空间
- **Docker**: 20.10+
- **Docker Compose**: 1.29+

### 推荐配置

- **操作系统**: Linux (Ubuntu 22.04 LTS)
- **CPU**: 4核
- **内存**: 8GB
- **磁盘**: 50GB SSD
- **网络**: 10Mbps+

### 生产环境配置

- **CPU**: 8核+
- **内存**: 16GB+
- **磁盘**: 100GB+ SSD
- **网络**: 100Mbps+

---

## 部署方式

### 方式一：一键部署（推荐）

适用于快速部署和测试环境。

```bash
# 1. 解压部署包
tar -xzf ai-operation-docker-package-1.0.0.tar.gz
cd ai-operation-docker-package-1.0.0

# 2. 执行一键部署
./scripts/deploy.sh
```

### 方式二：手动部署

适用于需要自定义配置的场景。

```bash
# 1. 加载镜像
docker load -i images/enhanced-api-server.tar
docker load -i images/dependencies.tar

# 2. 准备配置
cp configs/env-templates/.env.production .env
cp configs/docker-compose.yml .

# 3. 编辑配置
vim .env

# 4. 启动服务
docker-compose up -d
```

---

## 详细部署步骤

### 步骤1: 环境准备

#### 1.1 安装Docker

```bash
# Ubuntu/Debian
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER

# CentOS/RHEL
sudo yum install -y yum-utils
sudo yum-config-manager --add-repo https://download.docker.com/linux/centos/docker-ce.repo
sudo yum install -y docker-ce docker-ce-cli containerd.io
sudo systemctl start docker
sudo systemctl enable docker
```

#### 1.2 安装Docker Compose

```bash
sudo curl -L "https://github.com/docker/compose/releases/download/v2.20.0/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose
docker-compose --version
```

#### 1.3 配置系统参数

```bash
# 增加文件描述符限制
echo "* soft nofile 65536" | sudo tee -a /etc/security/limits.conf
echo "* hard nofile 65536" | sudo tee -a /etc/security/limits.conf

# Elasticsearch要求
echo "vm.max_map_count=262144" | sudo tee -a /etc/sysctl.conf
sudo sysctl -p
```

### 步骤2: 部署包准备

```bash
# 创建部署目录
sudo mkdir -p /opt/ai-operation
cd /opt/ai-operation

# 上传并解压部署包
tar -xzf ai-operation-docker-package-1.0.0.tar.gz
cd ai-operation-docker-package-1.0.0
```

### 步骤3: 配置修改

#### 3.1 选择环境配置

```bash
# 开发环境
cp configs/env-templates/.env.development .env

# 测试环境
cp configs/env-templates/.env.testing .env

# 生产环境
cp configs/env-templates/.env.production .env
```

#### 3.2 修改关键配置

编辑 `.env` 文件：

```bash
# ⚠️ 必须修改的配置
SECURITY_JWT_SECRET_KEY=$(openssl rand -hex 32)

# Elasticsearch配置 (如使用外部ES)
ELASTICSEARCH_URL=http://your-es-server:9200
ELASTICSEARCH_USERNAME=elastic
ELASTICSEARCH_PASSWORD=your_password

# Redis配置 (如使用外部Redis)
REDIS_URL=redis://:password@your-redis-server:6379/0

# Ollama配置 (如使用外部Ollama)
OLLAMA_BASE_URL=http://your-ollama-server:11434

# CORS配置
SECURITY_CORS_ORIGINS=["https://your-domain.com"]
```

### 步骤4: 启动服务

#### 4.1 加载镜像

```bash
docker load -i images/enhanced-api-server.tar
docker load -i images/dependencies.tar
```

#### 4.2 复制配置文件

```bash
cp configs/docker-compose.yml .
mkdir -p nginx
cp configs/services/nginx.conf nginx/
```

#### 4.3 创建必要目录

```bash
mkdir -p uploads knowledge_base logs
chmod 755 uploads knowledge_base logs
```

#### 4.4 启动服务

```bash
# 启动所有服务
docker-compose up -d

# 查看启动日志
docker-compose logs -f
```

### 步骤5: 验证部署

#### 5.1 检查服务状态

```bash
# 查看容器状态
docker-compose ps

# 所有服务应显示为 "Up" 状态
```

#### 5.2 健康检查

```bash
# 检查API服务
curl http://localhost:8000/health

# 检查Elasticsearch
curl http://localhost:9200/_cluster/health

# 检查Redis
docker exec -it ai_operation_redis redis-cli ping
```

#### 5.3 访问服务

- **API服务**: http://your-server-ip:8000
- **Elasticsearch**: http://your-server-ip:9200
- **Nginx代理**: http://your-server-ip:80

---

## 配置说明

### Docker Compose配置

`docker-compose.yml` 文件定义了以下服务：

| 服务名称 | 端口 | 说明 |
|---------|------|------|
| redis | 6379 | 缓存和会话存储 |
| elasticsearch | 9200, 9300 | 搜索引擎和主存储 |
| ollama | 11434 | 大模型服务 |
| enhanced_api_server | 8000 | 主API服务 |
| nginx | 80, 443 | 反向代理 |

### 环境变量配置

详见 [配置参数说明](CONFIGURATION.md)

---

## 服务管理

### 启动服务

```bash
# 启动所有服务
docker-compose up -d

# 启动特定服务
docker-compose up -d enhanced_api_server
```

### 停止服务

```bash
# 停止所有服务
docker-compose down

# 停止但保留数据
docker-compose stop
```

### 重启服务

```bash
# 重启所有服务
docker-compose restart

# 重启特定服务
docker-compose restart enhanced_api_server
```

### 查看日志

```bash
# 查看所有日志
docker-compose logs -f

# 查看特定服务日志
docker-compose logs -f enhanced_api_server

# 查看最近100行日志
docker-compose logs --tail=100
```

### 更新服务

```bash
# 拉取新镜像
docker load -i new-images.tar

# 重新创建容器
docker-compose up -d --force-recreate
```

---

## 数据备份与恢复

### 备份

#### 1. 备份Elasticsearch数据

```bash
# 创建快照仓库
curl -X PUT "localhost:9200/_snapshot/backup_repo" -H 'Content-Type: application/json' -d'
{
  "type": "fs",
  "settings": {
    "location": "/backups/elasticsearch"
  }
}'

# 创建快照
curl -X PUT "localhost:9200/_snapshot/backup_repo/snapshot_$(date +%Y%m%d)?wait_for_completion=true"
```

#### 2. 备份Redis数据

```bash
docker exec ai_operation_redis redis-cli BGSAVE
docker cp ai_operation_redis:/data/dump.rdb ./backup/redis-$(date +%Y%m%d).rdb
```

#### 3. 备份文件数据

```bash
tar -czf backup-files-$(date +%Y%m%d).tar.gz uploads knowledge_base
```

### 恢复

#### 1. 恢复Elasticsearch数据

```bash
curl -X POST "localhost:9200/_snapshot/backup_repo/snapshot_20240101/_restore"
```

#### 2. 恢复Redis数据

```bash
docker-compose stop redis
docker cp backup/redis-20240101.rdb ai_operation_redis:/data/dump.rdb
docker-compose start redis
```

#### 3. 恢复文件数据

```bash
tar -xzf backup-files-20240101.tar.gz
```

---

## 安全加固

### 1. 网络安全

```bash
# 配置防火墙
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw deny 9200/tcp  # 禁止外部访问Elasticsearch
sudo ufw enable
```

### 2. SSL/TLS配置

```bash
# 生成自签名证书
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout nginx/ssl/server.key \
  -out nginx/ssl/server.crt

# 更新nginx配置启用HTTPS
```

### 3. Elasticsearch安全

```bash
# 启用认证
# 在 docker-compose.yml 中添加:
environment:
  - xpack.security.enabled=true
  - ELASTIC_PASSWORD=your_strong_password
```

### 4. 定期更新

```bash
# 定期更新系统和Docker镜像
sudo apt update && sudo apt upgrade -y
docker-compose pull
docker-compose up -d
```

---

## 性能优化

### 1. Elasticsearch优化

```yaml
# docker-compose.yml
environment:
  - "ES_JAVA_OPTS=-Xms2g -Xmx2g"  # 增加堆内存
  - thread_pool.write.queue_size=1000
```

### 2. Redis优化

```yaml
# docker-compose.yml
command: >
  redis-server
  --maxmemory 1gb
  --maxmemory-policy allkeys-lru
  --save 900 1
  --save 300 10
```

### 3. 应用优化

```bash
# .env
APP_WORKER_COUNT=4  # 增加工作进程
REDIS_MAX_CONNECTIONS=50  # 增加Redis连接池
```

### 4. 系统优化

```bash
# 优化TCP参数
echo "net.core.somaxconn=1024" | sudo tee -a /etc/sysctl.conf
echo "net.ipv4.tcp_max_syn_backlog=2048" | sudo tee -a /etc/sysctl.conf
sudo sysctl -p
```

---

## 监控与日志

### 1. 日志收集

```bash
# 配置日志轮转
cat > /etc/logrotate.d/ai-operation <<EOF
/opt/ai-operation/logs/*.log {
    daily
    rotate 7
    compress
    delaycompress
    notifempty
    create 0644 root root
}
EOF
```

### 2. 性能监控

```bash
# 查看容器资源使用
docker stats

# 查看Elasticsearch指标
curl http://localhost:9200/_nodes/stats
```

---

## 故障排除

详见 [故障排除指南](TROUBLESHOOTING.md)

---

## 附录

### A. 端口映射表

| 服务 | 容器端口 | 主机端口 | 用途 |
|------|---------|---------|------|
| Redis | 6379 | 6379 | 缓存服务 |
| Elasticsearch | 9200 | 9200 | HTTP API |
| Elasticsearch | 9300 | 9300 | 节点通信 |
| Ollama | 11434 | 11434 | AI服务 |
| API Server | 8000 | 8000 | 主服务 |
| Nginx | 80 | 80 | HTTP |
| Nginx | 443 | 443 | HTTPS |

### B. 目录结构

```
/opt/ai-operation/
├── docker-compose.yml
├── .env
├── uploads/
├── knowledge_base/
├── logs/
├── nginx/
│   └── nginx.conf
└── backups/
```

### C. 相关文档

- [配置参数说明](CONFIGURATION.md)
- [故障排除指南](TROUBLESHOOTING.md)
- [API文档](API.md)
