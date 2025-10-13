# 运维智能诊断系统 - Docker部署指南

## 项目概述

运维智能诊断系统是一个基于AI大模型的智能运维诊断平台，支持智能问题分析、知识库管理和自动化诊断等功能。

### 核心特性

- ✅ **统一配置管理**: 基于Pydantic Settings的多层次配置系统
- ✅ **Elasticsearch存储**: 使用Elasticsearch作为主存储引擎
- ✅ **流式AI对话**: 基于Ollama的实时AI诊断
- ✅ **知识库管理**: 智能文档分块和向量化搜索
- ✅ **Docker部署**: 一键打包和部署
- ✅ **多环境支持**: 开发、测试、生产环境配置

### 技术栈

- **后端**: Python 3.11, FastAPI, Pydantic
- **存储**: Elasticsearch 7.17, Redis 7
- **AI服务**: Ollama (支持Qwen2、Llama3等模型)
- **容器化**: Docker, Docker Compose
- **反向代理**: Nginx

---

## 快速开始

### 前置要求

- Docker 20.10+
- Docker Compose 1.29+
- 最低配置: 4GB内存, 2核CPU, 20GB磁盘

### 一键部署

```bash
# 1. 克隆项目
git clone <repository-url>
cd AIOperation

# 2. 启动服务 (最小化环境)
./scripts/start_services.sh minimal

# 3. 等待服务就绪
./scripts/health_check.sh

# 4. 访问服务
curl http://localhost:8000/health
```

### 生产部署

```bash
# 1. 准备环境配置
cp .env.production .env

# 2. 修改关键配置
vim .env
# 必须修改: SECURITY_JWT_SECRET_KEY

# 3. 启动生产环境
./scripts/start_services.sh production

# 4. 验证部署
./scripts/health_check.sh
```

---

## 目录结构

```
AIOperation/
├── config/                      # 配置模块
│   ├── unified_config.py        # 统一配置管理
│   ├── settings.py              # 应用设置
│   └── __init__.py
├── config.yaml                  # 基础配置文件
├── .env.development             # 开发环境配置
├── .env.testing                 # 测试环境配置
├── .env.production              # 生产环境配置
├── docker-compose.production.yml  # 生产环境编排
├── docker-compose.dev-new.yml     # 开发环境编排
├── docker-compose.minimal-new.yml # 最小化环境编排
├── enhanced_api_server_v2.py    # 主服务入口
├── elasticsearch_simple_client.py # ES客户端
├── scripts/                     # 管理脚本
│   ├── build_docker_package.sh  # 打包脚本
│   ├── cleanup_postgresql.sh    # PostgreSQL清理
│   ├── start_services.sh        # 启动服务
│   ├── stop_services.sh         # 停止服务
│   ├── restart_services.sh      # 重启服务
│   ├── backup.sh                # 数据备份
│   └── health_check.sh          # 健康检查
├── docs/                        # 文档
│   ├── CONFIGURATION.md         # 配置说明
│   ├── DEPLOYMENT.md            # 部署指南
│   └── TROUBLESHOOTING.md       # 故障排除
├── uploads/                     # 文件上传目录
├── knowledge_base/              # 知识库目录
└── logs/                        # 日志目录
```

---

## 配置管理

### 配置优先级

1. **命令行参数** (最高)
2. **环境变量**
3. **环境配置文件** (.env.production)
4. **基础配置** (config.yaml)
5. **代码默认值** (最低)

### 关键配置项

| 配置项 | 环境变量 | 说明 |
|--------|---------|------|
| Elasticsearch | `ELASTICSEARCH_URL` | 主存储地址 |
| Redis | `REDIS_URL` | 缓存地址 |
| Ollama | `OLLAMA_BASE_URL` | AI服务地址 |
| JWT密钥 | `SECURITY_JWT_SECRET_KEY` | ⚠️ 生产环境必改 |
| CORS | `SECURITY_CORS_ORIGINS` | 跨域配置 |

详细配置说明: [CONFIGURATION.md](docs/CONFIGURATION.md)

---

## 服务管理

### 启动服务

```bash
# 最小化环境 (适合开发测试)
./scripts/start_services.sh minimal

# 开发环境
./scripts/start_services.sh development

# 生产环境
./scripts/start_services.sh production
```

### 停止服务

```bash
# 停止服务 (保留数据)
./scripts/stop_services.sh production

# 停止服务并删除数据
./scripts/stop_services.sh production remove-volumes
```

### 重启服务

```bash
./scripts/restart_services.sh production
```

### 健康检查

```bash
./scripts/health_check.sh
```

### 查看日志

```bash
# 查看所有服务日志
docker-compose -f docker-compose.production.yml logs -f

# 查看特定服务日志
docker-compose -f docker-compose.production.yml logs -f enhanced_api_server

# 查看最近100行
docker-compose -f docker-compose.production.yml logs --tail=100
```

---

## Docker打包

### 构建部署包

```bash
# 执行打包脚本
./scripts/build_docker_package.sh

# 打包产物
ls -lh dist/ai-operation-docker-package-*.tar.gz
```

### 部署包内容

- Docker镜像文件
- 配置文件模板
- 部署脚本
- 初始化数据
- 部署文档

### 使用部署包

```bash
# 1. 解压部署包
tar -xzf ai-operation-docker-package-1.0.0.tar.gz
cd ai-operation-docker-package-1.0.0

# 2. 执行部署
./scripts/deploy.sh

# 3. 验证部署
curl http://localhost:8000/health
```

---

## 数据备份与恢复

### 备份

```bash
# 执行备份
./scripts/backup.sh

# 备份内容
# - Elasticsearch快照
# - Redis数据
# - 上传文件
# - 知识库文件
# - 配置文件
```

### 恢复

```bash
# 恢复数据
./scripts/restore.sh backups/backup-YYYYMMDD-HHMMSS
```

---

## PostgreSQL清理

系统已从PostgreSQL迁移到Elasticsearch，执行清理脚本移除遗留代码：

```bash
# 执行清理
./scripts/cleanup_postgresql.sh

# 清理内容
# - 删除数据库模型文件
# - 移除PostgreSQL配置
# - 清理Docker编排中的postgres服务
# - 更新依赖文件
```

---

## API文档

### 健康检查

```bash
GET /health
```

响应:
```json
{
  "status": "healthy",
  "timestamp": "2024-01-01T00:00:00Z"
}
```

### 知识库管理

```bash
# 上传文档
POST /api/knowledge/upload
Content-Type: multipart/form-data

# 列出文档
GET /api/knowledge/documents

# 删除文档
DELETE /api/knowledge/documents/{doc_id}

# 搜索文档
GET /api/knowledge/search?q=关键词
```

### 诊断会话

```bash
# 创建会话
POST /api/diagnosis/sessions

# 发送消息 (流式)
POST /api/diagnosis/sessions/{session_id}/messages

# 获取历史
GET /api/diagnosis/sessions/{session_id}/history
```

---

## 监控和日志

### 服务监控

```bash
# 查看容器状态
docker-compose ps

# 查看资源使用
docker stats

# 查看Elasticsearch健康
curl http://localhost:9200/_cluster/health?pretty
```

### 日志管理

```bash
# 应用日志
tail -f logs/app.log

# Elasticsearch日志
docker-compose logs elasticsearch

# 所有服务日志
docker-compose logs -f
```

---

## 性能优化

### Elasticsearch优化

```yaml
# docker-compose.yml
environment:
  - "ES_JAVA_OPTS=-Xms2g -Xmx2g"  # 增加堆内存
```

### Redis优化

```yaml
# docker-compose.yml
command: redis-server --maxmemory 1gb --maxmemory-policy allkeys-lru
```

### 应用优化

```bash
# .env
APP_WORKER_COUNT=4  # 增加工作进程
```

---

## 安全加固

### 1. 修改默认密钥

```bash
# 生成强随机密钥
SECURITY_JWT_SECRET_KEY=$(openssl rand -hex 32)
```

### 2. 配置CORS

```bash
# 仅允许信任域名
SECURITY_CORS_ORIGINS=["https://your-domain.com"]
```

### 3. 启用Elasticsearch认证

```yaml
environment:
  - xpack.security.enabled=true
  - ELASTIC_PASSWORD=strong_password
```

### 4. 配置SSL/TLS

```bash
# 生成证书
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout nginx/ssl/server.key \
  -out nginx/ssl/server.crt
```

---

## 故障排除

常见问题及解决方案: [TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md)

### 快速诊断

```bash
# 执行健康检查
./scripts/health_check.sh

# 查看错误日志
docker-compose logs | grep -i error

# 检查端口占用
netstat -tlnp | grep -E '(6379|9200|11434|8000)'
```

---

## 版本历史

### v1.0.0 (2024-01-01)

- ✅ 统一配置管理系统
- ✅ Elasticsearch存储引擎
- ✅ Docker一键打包部署
- ✅ 多环境支持
- ✅ PostgreSQL代码清理
- ✅ 完整部署文档

---

## 相关文档

- [配置参数说明](docs/CONFIGURATION.md)
- [详细部署指南](docs/DEPLOYMENT.md)
- [故障排除指南](docs/TROUBLESHOOTING.md)

---

## 支持与反馈

如遇到问题，请提供：

1. 系统诊断报告: `./scripts/health_check.sh > report.txt`
2. 完整日志: `docker-compose logs > logs.txt`
3. 配置文件: `.env`, `docker-compose.yml`
4. 错误截图

---

## 许可证

[Apache License 2.0]
