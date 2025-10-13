# 配置参数说明文档

## 目录
- [应用配置](#应用配置)
- [Elasticsearch配置](#elasticsearch配置)
- [缓存配置](#缓存配置)
- [AI服务配置](#ai服务配置)
- [安全配置](#安全配置)
- [监控配置](#监控配置)
- [文件存储配置](#文件存储配置)
- [知识库配置](#知识库配置)
- [会话配置](#会话配置)

---

## 应用配置

### 环境变量前缀: `APP_`

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `APP_NAME` | string | "运维智能诊断系统" | 应用名称 |
| `APP_VERSION` | string | "1.0.0" | 应用版本 |
| `APP_DEBUG_MODE` | boolean | false | 调试模式 |
| `APP_LOG_LEVEL` | string | "INFO" | 日志级别 (DEBUG/INFO/WARNING/ERROR) |
| `APP_HOST` | string | "0.0.0.0" | 服务监听地址 |
| `APP_PORT` | integer | 8000 | 服务端口 |
| `APP_WORKER_COUNT` | integer | 1 | 工作进程数 |

### 配置示例

```bash
# 开发环境
APP_DEBUG_MODE=true
APP_LOG_LEVEL=DEBUG
APP_PORT=8000

# 生产环境
APP_DEBUG_MODE=false
APP_LOG_LEVEL=INFO
APP_WORKER_COUNT=4
```

---

## Elasticsearch配置

### 环境变量前缀: `ELASTICSEARCH_`

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `ELASTICSEARCH_URL` | string | "http://localhost:9200" | Elasticsearch地址 |
| `ELASTICSEARCH_USERNAME` | string | null | 用户名 |
| `ELASTICSEARCH_PASSWORD` | string | null | 密码 |
| `ELASTICSEARCH_INDEX_PREFIX` | string | "ai_operation" | 索引前缀 |
| `ELASTICSEARCH_CONNECTION_TIMEOUT` | integer | 30 | 连接超时(秒) |
| `ELASTICSEARCH_REQUEST_TIMEOUT` | integer | 60 | 请求超时(秒) |
| `ELASTICSEARCH_SSL_VERIFY` | boolean | false | SSL验证 |
| `ELASTICSEARCH_MAX_RETRIES` | integer | 3 | 最大重试次数 |

### 配置示例

```bash
# 单节点Elasticsearch
ELASTICSEARCH_URL=http://elasticsearch:9200

# 集群Elasticsearch (带认证)
ELASTICSEARCH_URL=https://es-cluster.example.com:9200
ELASTICSEARCH_USERNAME=elastic
ELASTICSEARCH_PASSWORD=your_password
ELASTICSEARCH_SSL_VERIFY=true
```

---

## 缓存配置

### 环境变量前缀: `REDIS_`

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `REDIS_URL` | string | "redis://localhost:6379/0" | Redis地址 |
| `REDIS_PASSWORD` | string | null | Redis密码 |
| `REDIS_MAX_CONNECTIONS` | integer | 20 | 最大连接数 |
| `REDIS_DECODE_RESPONSES` | boolean | true | 解码响应 |
| `REDIS_CONNECTION_TIMEOUT` | integer | 5 | 连接超时(秒) |
| `REDIS_SOCKET_TIMEOUT` | integer | 5 | Socket超时(秒) |

### 配置示例

```bash
# 无密码Redis
REDIS_URL=redis://redis:6379/0

# 带密码Redis
REDIS_URL=redis://:password@redis:6379/0
REDIS_PASSWORD=your_redis_password
```

---

## AI服务配置

### 环境变量前缀: `OLLAMA_`

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `OLLAMA_BASE_URL` | string | "http://localhost:11434" | Ollama服务地址 |
| `OLLAMA_DEFAULT_MODEL` | string | "qwen2:7b" | 默认模型 |
| `OLLAMA_REQUEST_TIMEOUT` | integer | 120 | 请求超时(秒) |
| `OLLAMA_MAX_RETRIES` | integer | 3 | 最大重试次数 |
| `OLLAMA_TEMPERATURE` | float | 0.7 | 温度参数 (0-2) |
| `OLLAMA_MAX_TOKENS` | integer | 2000 | 最大Token数 |
| `OLLAMA_STREAM` | boolean | true | 启用流式输出 |

### 配置示例

```bash
# 标准配置
OLLAMA_BASE_URL=http://ollama:11434
OLLAMA_DEFAULT_MODEL=qwen2:7b
OLLAMA_TEMPERATURE=0.7

# 高精度配置
OLLAMA_TEMPERATURE=0.3
OLLAMA_MAX_TOKENS=4000
```

---

## 安全配置

### 环境变量前缀: `SECURITY_`

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `SECURITY_JWT_SECRET_KEY` | string | (必须修改) | JWT密钥 (最少32字符) |
| `SECURITY_JWT_ALGORITHM` | string | "HS256" | JWT算法 |
| `SECURITY_TOKEN_EXPIRE_MINUTES` | integer | 60 | Token过期时间(分钟) |
| `SECURITY_CORS_ORIGINS` | list | ["http://localhost:3000"] | CORS允许源 |
| `SECURITY_RATE_LIMIT_PER_MINUTE` | integer | 60 | 每分钟请求限制 |

### 配置示例

```bash
# ⚠️ 生产环境必须修改JWT密钥！
SECURITY_JWT_SECRET_KEY=$(openssl rand -hex 32)
SECURITY_TOKEN_EXPIRE_MINUTES=60
SECURITY_CORS_ORIGINS=["https://your-domain.com"]
```

### 安全建议

1. **JWT密钥**: 生产环境必须使用强随机密钥
2. **CORS配置**: 仅允许信任的域名
3. **速率限制**: 根据实际负载调整

---

## 监控配置

### 环境变量前缀: `MONITORING_`

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `MONITORING_ENABLE_METRICS` | boolean | true | 启用指标收集 |
| `MONITORING_METRICS_PORT` | integer | 9090 | 指标端口 |
| `MONITORING_HEALTH_CHECK_INTERVAL` | integer | 30 | 健康检查间隔(秒) |
| `MONITORING_LOG_REQUESTS` | boolean | true | 记录请求日志 |

### 配置示例

```bash
# 生产环境 (关闭详细日志)
MONITORING_ENABLE_METRICS=true
MONITORING_LOG_REQUESTS=false

# 开发环境 (开启详细日志)
MONITORING_LOG_REQUESTS=true
```

---

## 文件存储配置

### 环境变量前缀: `STORAGE_`

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `STORAGE_UPLOAD_DIR` | string | "./uploads" | 上传目录 |
| `STORAGE_KNOWLEDGE_BASE_DIR` | string | "./knowledge_base" | 知识库目录 |
| `STORAGE_MAX_FILE_SIZE_MB` | integer | 50 | 最大文件大小(MB) |
| `STORAGE_ALLOWED_EXTENSIONS` | list | [".md", ".txt", ...] | 允许的文件扩展名 |

### 配置示例

```bash
# Docker环境
STORAGE_UPLOAD_DIR=/app/uploads
STORAGE_KNOWLEDGE_BASE_DIR=/app/knowledge_base
STORAGE_MAX_FILE_SIZE_MB=100

# 本地开发
STORAGE_UPLOAD_DIR=./uploads
STORAGE_KNOWLEDGE_BASE_DIR=./knowledge_base
```

---

## 知识库配置

### 环境变量前缀: `KNOWLEDGE_`

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `KNOWLEDGE_CHUNK_SIZE` | integer | 1000 | 分块大小(字符) |
| `KNOWLEDGE_OVERLAP` | integer | 200 | 重叠大小(字符) |
| `KNOWLEDGE_MAX_SEARCH_RESULTS` | integer | 10 | 最大搜索结果数 |
| `KNOWLEDGE_SIMILARITY_THRESHOLD` | float | 0.7 | 相似度阈值 (0-1) |

### 配置示例

```bash
# 高精度配置
KNOWLEDGE_CHUNK_SIZE=800
KNOWLEDGE_OVERLAP=200
KNOWLEDGE_SIMILARITY_THRESHOLD=0.8

# 高召回配置
KNOWLEDGE_CHUNK_SIZE=1200
KNOWLEDGE_MAX_SEARCH_RESULTS=20
KNOWLEDGE_SIMILARITY_THRESHOLD=0.6
```

---

## 会话配置

### 环境变量前缀: `SESSION_`

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `SESSION_TIMEOUT` | integer | 1800 | 会话超时(秒) |
| `SESSION_MAX_TURNS` | integer | 20 | 最大对话轮次 |
| `SESSION_MAX_CONCURRENT` | integer | 100 | 最大并发会话数 |

### 配置示例

```bash
# 长会话配置
SESSION_TIMEOUT=3600
SESSION_MAX_TURNS=50

# 高并发配置
SESSION_MAX_CONCURRENT=500
```

---

## 配置优先级

系统按以下优先级加载配置：

1. **命令行参数** (最高优先级)
2. **环境变量**
3. **环境特定配置文件** (`.env.production`)
4. **基础配置文件** (`config.yaml`)
5. **代码默认值** (最低优先级)

---

## 多环境配置

### 开发环境
```bash
cp .env.development .env
```

### 测试环境
```bash
cp .env.testing .env
```

### 生产环境
```bash
cp .env.production .env
# ⚠️ 修改敏感配置！
```

---

## 配置验证

启动服务时会自动验证配置：

```bash
python -c "from config.unified_config import config; print(config.validate_config())"
```

---

## 常见问题

### Q: 如何修改JWT密钥？
A: 编辑 `.env` 文件，设置 `SECURITY_JWT_SECRET_KEY`

### Q: 如何增加文件上传大小限制？
A: 修改 `STORAGE_MAX_FILE_SIZE_MB` 参数

### Q: 如何配置Elasticsearch集群？
A: 设置 `ELASTICSEARCH_URL` 为集群地址，并配置认证信息

---

## 相关文档

- [部署指南](DEPLOYMENT.md)
- [故障排除](TROUBLESHOOTING.md)
- [快速开始](README.md)
