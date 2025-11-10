# Ollama 502 Bad Gateway 错误解决方案

## 问题描述

在使用 AI 诊断系统时，后端日志出现以下错误：

```
HTTP Request: POST http://localhost:11434/api/generate "HTTP/1.1 502 Bad Gateway"
❌ Generation failed [model=ModelType.QWEN2 error=Server error '502 Bad Gateway']
❌ Ollama generate failed [error=Ollama连接失败: Server error '502 Bad Gateway']
```

## 根本原因

**502 Bad Gateway** 错误表示虽然 Ollama 服务端口（11434）是开放的，但服务内部出现了问题，无法正常处理请求。常见原因包括：

1. **Ollama 服务卡住或崩溃**：模型加载失败或处理请求时出现内部错误
2. **模型加载超时**：大模型（如 qwen2:7b）加载时间过长或内存不足
3. **容器资源不足**：内存、CPU 资源耗尽导致服务无响应
4. **并发请求过多**：多个并发请求导致服务过载

## 快速修复步骤

### 方法一：使用自动修复脚本（推荐）

```bash
# 进入项目目录
cd d:\WorkSpace\AIOperation

# 运行修复脚本
python scripts/fix_ollama_502.py
```

脚本会自动执行以下操作：
1. ✅ 检查 Ollama 容器状态
2. ✅ 检查 API 响应
3. ✅ 检测到问题时自动重启容器
4. ✅ 等待服务就绪并验证
5. ✅ 测试模型生成功能

### 方法二：手动修复

#### 1. 检查 Ollama 容器状态

```bash
# 查看容器状态
docker ps -a | findstr ollama
```

#### 2. 重启 Ollama 容器

```bash
# 重启容器
docker restart aioperation-ollama-1
```

#### 3. 等待服务就绪（约 10-30 秒）

```bash
# 等待 10 秒
timeout /t 10 /nobreak
```

#### 4. 验证 API 响应

```bash
# 测试 API
curl http://localhost:11434/api/tags
```

期望看到状态码 200 和模型列表。

#### 5. 检查模型是否可用

```bash
# 列出已安装的模型
docker exec aioperation-ollama-1 ollama list
```

应该看到 `qwen2:7b` 模型。

#### 6. 测试模型生成

```bash
# 测试简单生成
docker exec aioperation-ollama-1 ollama run qwen2:7b "你好"
```

## 预防措施

### 1. 配置健康检查

在 `docker-compose.yml` 中为 Ollama 服务添加健康检查：

```yaml
ollama:
  image: ollama/ollama:latest
  healthcheck:
    test: ["CMD", "curl", "-f", "http://localhost:11434/api/tags"]
    interval: 30s
    timeout: 10s
    retries: 3
    start_period: 60s
```

### 2. 优化资源限制

确保 Ollama 容器有足够的资源：

```yaml
ollama:
  deploy:
    resources:
      limits:
        memory: 8G
        cpus: '4'
      reservations:
        memory: 4G
        cpus: '2'
```

### 3. 配置超时和重试

在后端代码中已经配置了合理的超时：

```python
# backend/app/core/config.py
class OllamaSettings(BaseSettings):
    timeout: int = Field(default=300)         # 总超时 5 分钟
    read_timeout: int = Field(default=300)    # 读取超时 5 分钟
    connect_timeout: int = Field(default=10)  # 连接超时 10 秒
    max_retries: int = Field(default=2)       # 最大重试次数
```

### 4. 监控容器日志

定期检查容器日志以发现潜在问题：

```bash
# 查看最新 50 行日志
docker logs --tail 50 aioperation-ollama-1

# 实时查看日志
docker logs -f aioperation-ollama-1
```

### 5. 设置自动重启策略

确保容器配置了自动重启：

```yaml
ollama:
  restart: unless-stopped
```

## 常见问题排查

### Q1: 重启后仍然返回 502

**可能原因**：模型加载时间过长

**解决方案**：
```bash
# 等待更长时间（1-2 分钟）
timeout /t 60 /nobreak

# 再次检查
curl http://localhost:11434/api/tags
```

### Q2: API 连接被拒绝（Connection refused）

**可能原因**：容器未启动

**解决方案**：
```bash
# 启动容器
docker start aioperation-ollama-1

# 或重新启动整个服务
docker-compose up -d
```

### Q3: 模型响应极慢

**可能原因**：系统资源不足

**解决方案**：
1. 检查系统内存使用：`docker stats aioperation-ollama-1`
2. 如果内存不足，考虑使用更小的模型（如 `qwen2:3b`）
3. 增加系统可用内存

### Q4: 模型未安装

**可能原因**：模型拉取失败或未完成

**解决方案**：
```bash
# 重新拉取模型
docker exec aioperation-ollama-1 ollama pull qwen2:7b

# 等待下载完成（约 4-5 GB）
```

## 监控和日志

### 实时监控容器状态

```bash
# 查看资源使用
docker stats aioperation-ollama-1

# 查看详细信息
docker inspect aioperation-ollama-1
```

### 日志分析

正常运行时的日志特征：
```
✅ llama runner started in 62.51 seconds
✅ loaded runners count=1
✅ llama runner started in 62.58 seconds
✅ [GIN] 2025/10/13 - 17:12:41 | 200 | ... | POST "/api/generate"
```

异常日志特征：
```
❌ llm server not responding
❌ llm server loading model (持续时间过长)
❌ 502 Bad Gateway
❌ timeout
```

## 进阶优化

### 1. 配置环境变量

```bash
# 设置 Ollama 环境变量
OLLAMA_NUM_PARALLEL=2       # 并行请求数
OLLAMA_MAX_LOADED_MODELS=1  # 同时加载的模型数
OLLAMA_KEEP_ALIVE=5m        # 模型保活时间
```

### 2. 使用更轻量的模型

如果系统资源有限，可以切换到更小的模型：

```bash
# 拉取 3B 模型（约 2GB）
docker exec aioperation-ollama-1 ollama pull qwen2:3b

# 或使用 1.5B 模型
docker exec aioperation-ollama-1 ollama pull qwen2:1.5b
```

然后在配置文件中修改默认模型：

```python
# backend/app/core/config.py
default_model: str = Field(default="qwen2:3b")
```

### 3. 配置代理缓存

使用 Nginx 反向代理缓存 Ollama 响应：

```nginx
location /ollama/ {
    proxy_pass http://ollama:11434/;
    proxy_cache ollama_cache;
    proxy_cache_valid 200 1h;
}
```

## 相关文档

- [Ollama 官方文档](https://github.com/ollama/ollama/blob/main/docs/troubleshooting.md)
- [Docker 容器健康检查](https://docs.docker.com/engine/reference/builder/#healthcheck)
- [FastAPI 超时配置](https://www.starlette.io/config/)

## 总结

Ollama 502 错误通常是暂时性的服务问题，通过简单的**容器重启**即可解决。为了避免类似问题：

1. ✅ 使用提供的自动修复脚本
2. ✅ 配置健康检查和自动重启
3. ✅ 确保足够的系统资源
4. ✅ 定期监控容器日志
5. ✅ 根据需要调整模型大小

如果问题持续存在，请检查系统资源（内存、CPU）并考虑升级硬件配置。
