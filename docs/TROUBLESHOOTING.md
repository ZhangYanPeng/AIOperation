# 故障排除指南

## 目录
- [常见问题](#常见问题)
- [服务启动问题](#服务启动问题)
- [连接问题](#连接问题)
- [性能问题](#性能问题)
- [数据问题](#数据问题)
- [安全问题](#安全问题)
- [日志分析](#日志分析)
- [诊断工具](#诊断工具)

---

## 常见问题

### Q1: 服务启动失败

**症状**: `docker-compose up -d` 执行后容器未正常运行

**排查步骤**:

```bash
# 1. 查看容器状态
docker-compose ps

# 2. 查看启动日志
docker-compose logs

# 3. 检查端口占用
netstat -tlnp | grep -E '(6379|9200|11434|8000)'

# 4. 检查磁盘空间
df -h

# 5. 检查内存
free -h
```

**解决方案**:

```bash
# 清理已停止的容器
docker-compose down
docker system prune -f

# 重新启动
docker-compose up -d
```

---

### Q2: Elasticsearch启动失败

**症状**: Elasticsearch容器反复重启

**原因**: 
- 内存不足
- vm.max_map_count设置过低
- 磁盘空间不足

**解决方案**:

```bash
# 1. 设置vm.max_map_count
echo "vm.max_map_count=262144" | sudo tee -a /etc/sysctl.conf
sudo sysctl -p

# 2. 增加JVM堆内存 (在docker-compose.yml中)
environment:
  - "ES_JAVA_OPTS=-Xms2g -Xmx2g"

# 3. 检查磁盘空间
df -h /var/lib/docker

# 4. 重启Elasticsearch
docker-compose restart elasticsearch
```

---

### Q3: 无法连接到Ollama服务

**症状**: API调用返回"Connection refused"或超时

**排查步骤**:

```bash
# 1. 检查Ollama容器状态
docker-compose ps ollama

# 2. 检查Ollama日志
docker-compose logs ollama

# 3. 测试Ollama连接
curl http://localhost:11434/api/tags

# 4. 检查模型是否下载
docker exec -it ai_operation_ollama ollama list
```

**解决方案**:

```bash
# 如果模型未下载
docker exec -it ai_operation_ollama ollama pull qwen2:7b

# 重启Ollama服务
docker-compose restart ollama
```

---

### Q4: Redis连接失败

**症状**: "Error connecting to Redis"

**排查步骤**:

```bash
# 1. 检查Redis状态
docker-compose ps redis

# 2. 测试Redis连接
docker exec -it ai_operation_redis redis-cli ping

# 3. 检查密码配置
# 查看docker-compose.yml中的Redis配置
```

**解决方案**:

```bash
# 检查.env中的Redis配置
grep REDIS_URL .env

# 重启Redis
docker-compose restart redis
```

---

## 服务启动问题

### 问题: 端口冲突

**症状**: "Bind for 0.0.0.0:8000 failed: port is already allocated"

**解决方案**:

```bash
# 1. 查找占用端口的进程
sudo lsof -i :8000

# 2. 停止占用进程
sudo kill <PID>

# 或修改docker-compose.yml使用其他端口
ports:
  - "8001:8000"
```

---

### 问题: 依赖服务未就绪

**症状**: API服务启动但立即退出

**解决方案**:

```bash
# 确保依赖服务先启动
docker-compose up -d redis elasticsearch ollama

# 等待30秒
sleep 30

# 再启动主服务
docker-compose up -d enhanced_api_server
```

---

### 问题: 镜像加载失败

**症状**: "Error loading image"

**解决方案**:

```bash
# 1. 检查镜像文件完整性
md5sum images/*.tar

# 2. 重新加载镜像
docker load -i images/enhanced-api-server.tar
docker load -i images/dependencies.tar

# 3. 验证镜像
docker images | grep ai-operation
```

---

## 连接问题

### 问题: Elasticsearch连接超时

**症状**: "ConnectionTimeout: Connection timeout"

**诊断**:

```bash
# 1. 检查Elasticsearch健康状态
curl http://localhost:9200/_cluster/health

# 2. 检查网络连接
docker network inspect ai-operation-network

# 3. 查看Elasticsearch日志
docker-compose logs elasticsearch | tail -100
```

**解决方案**:

```bash
# 增加连接超时 (在.env中)
ELASTICSEARCH_CONNECTION_TIMEOUT=60
ELASTICSEARCH_REQUEST_TIMEOUT=120

# 重启服务
docker-compose restart enhanced_api_server
```

---

### 问题: 跨容器通信失败

**症状**: 服务之间无法通信

**解决方案**:

```bash
# 1. 检查网络
docker network ls
docker network inspect ai-operation-network

# 2. 重建网络
docker-compose down
docker network prune
docker-compose up -d

# 3. 测试容器间连通性
docker exec enhanced_api_server ping elasticsearch
```

---

## 性能问题

### 问题: 响应速度慢

**诊断**:

```bash
# 1. 查看容器资源使用
docker stats

# 2. 查看Elasticsearch性能
curl http://localhost:9200/_nodes/stats

# 3. 查看Redis性能
docker exec ai_operation_redis redis-cli INFO stats
```

**优化方案**:

```bash
# 1. 增加工作进程 (在.env中)
APP_WORKER_COUNT=4

# 2. 增加Elasticsearch内存
# 在docker-compose.yml中
ES_JAVA_OPTS=-Xms2g -Xmx2g

# 3. 优化Redis
# 在docker-compose.yml中
command: redis-server --maxmemory 1gb --maxmemory-policy allkeys-lru
```

---

### 问题: 内存占用过高

**诊断**:

```bash
# 查看内存使用
docker stats --no-stream

# 查看系统内存
free -h
```

**解决方案**:

```bash
# 1. 限制容器内存 (在docker-compose.yml中)
services:
  enhanced_api_server:
    mem_limit: 2g
    memswap_limit: 2g

# 2. 清理缓存
docker exec ai_operation_redis redis-cli FLUSHDB

# 3. 重启服务
docker-compose restart
```

---

### 问题: 磁盘空间不足

**症状**: "No space left on device"

**解决方案**:

```bash
# 1. 清理Docker资源
docker system prune -a --volumes

# 2. 清理日志
find ./logs -name "*.log" -mtime +7 -delete

# 3. 清理Elasticsearch旧数据
curl -X DELETE "localhost:9200/old-index-*"

# 4. 配置日志轮转
# 见部署指南中的日志配置
```

---

## 数据问题

### 问题: 数据丢失

**预防措施**:

```bash
# 定期备份脚本
#!/bin/bash
BACKUP_DIR=/backups/$(date +%Y%m%d)
mkdir -p $BACKUP_DIR

# 备份Elasticsearch
docker exec ai_operation_elasticsearch \
  curl -X PUT "localhost:9200/_snapshot/backup/snapshot_$(date +%Y%m%d)"

# 备份Redis
docker exec ai_operation_redis redis-cli BGSAVE
docker cp ai_operation_redis:/data/dump.rdb $BACKUP_DIR/

# 备份文件
tar -czf $BACKUP_DIR/files.tar.gz uploads knowledge_base
```

---

### 问题: 索引损坏

**症状**: Elasticsearch查询返回错误

**解决方案**:

```bash
# 1. 检查索引健康
curl http://localhost:9200/_cat/indices?v

# 2. 修复索引
curl -X POST "localhost:9200/ai_operation_*/_forcemerge?max_num_segments=1"

# 3. 如果无法修复，重建索引
curl -X DELETE "localhost:9200/corrupted_index"
# 重新导入数据
```

---

## 安全问题

### 问题: 未授权访问

**加固措施**:

```bash
# 1. 启用Elasticsearch认证
# 在docker-compose.yml中
environment:
  - xpack.security.enabled=true
  - ELASTIC_PASSWORD=strong_password

# 2. 配置防火墙
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw deny 9200/tcp
sudo ufw enable

# 3. 使用强JWT密钥
# 在.env中
SECURITY_JWT_SECRET_KEY=$(openssl rand -hex 32)
```

---

### 问题: SSL证书问题

**解决方案**:

```bash
# 生成自签名证书
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout ssl/server.key \
  -out ssl/server.crt

# 配置Nginx使用SSL
# 在nginx.conf中添加SSL配置
```

---

## 日志分析

### 查看关键日志

```bash
# 1. API服务日志
docker-compose logs -f enhanced_api_server | grep ERROR

# 2. Elasticsearch日志
docker-compose logs elasticsearch | grep -i "error\|exception"

# 3. 系统日志
tail -f logs/app.log

# 4. 实时监控所有错误
docker-compose logs -f | grep -i "error\|exception\|failed"
```

---

### 日志级别调整

```bash
# 开启DEBUG日志 (在.env中)
APP_LOG_LEVEL=DEBUG
MONITORING_LOG_REQUESTS=true

# 重启服务
docker-compose restart enhanced_api_server
```

---

## 诊断工具

### 系统诊断脚本

创建 `diagnose.sh`:

```bash
#!/bin/bash

echo "=== 系统诊断报告 ==="
echo ""

echo "1. Docker版本:"
docker --version
docker-compose --version
echo ""

echo "2. 容器状态:"
docker-compose ps
echo ""

echo "3. 资源使用:"
docker stats --no-stream
echo ""

echo "4. 磁盘空间:"
df -h
echo ""

echo "5. 内存状态:"
free -h
echo ""

echo "6. 端口监听:"
netstat -tlnp | grep -E '(6379|9200|11434|8000)'
echo ""

echo "7. 服务健康检查:"
echo "Redis:"
docker exec ai_operation_redis redis-cli ping

echo "Elasticsearch:"
curl -s http://localhost:9200/_cluster/health | jq .

echo "API Server:"
curl -s http://localhost:8000/health
echo ""

echo "8. 最近错误日志:"
docker-compose logs --tail=50 | grep -i error
echo ""
```

使用方法:

```bash
chmod +x diagnose.sh
./diagnose.sh > diagnostic_report.txt
```

---

### 健康检查脚本

创建 `health_check.sh`:

```bash
#!/bin/bash

check_service() {
    local service=$1
    local url=$2
    
    if curl -s -f "$url" > /dev/null 2>&1; then
        echo "✅ $service: OK"
        return 0
    else
        echo "❌ $service: FAILED"
        return 1
    fi
}

check_service "API Server" "http://localhost:8000/health"
check_service "Elasticsearch" "http://localhost:9200/_cluster/health"
check_service "Ollama" "http://localhost:11434/api/tags"
```

---

## 紧急恢复流程

### 完全重启

```bash
# 1. 停止所有服务
docker-compose down

# 2. 清理资源
docker system prune -f

# 3. 重新启动
docker-compose up -d

# 4. 等待服务就绪
sleep 30

# 5. 验证服务
./health_check.sh
```

---

### 数据恢复

```bash
# 1. 停止服务
docker-compose down

# 2. 恢复备份数据
tar -xzf backup-files-YYYYMMDD.tar.gz
docker cp backup/redis.rdb ai_operation_redis:/data/dump.rdb

# 3. 启动服务
docker-compose up -d

# 4. 验证数据
curl http://localhost:8000/api/knowledge/documents
```

---

## 联系支持

如果以上方法无法解决问题，请收集以下信息：

1. 诊断报告: `./diagnose.sh > diagnostic_report.txt`
2. 完整日志: `docker-compose logs > full_logs.txt`
3. 配置文件: `.env`, `docker-compose.yml`
4. 错误截图

---

## 相关文档

- [部署指南](DEPLOYMENT.md)
- [配置参数说明](CONFIGURATION.md)
- [快速开始](README.md)
