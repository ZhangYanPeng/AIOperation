# 运维智能诊断系统

基于 AgentScope 和完全开源技术栈构建的智能运维诊断系统，支持类似 Qoder 的流式交互体验。

## 🚀 系统特性

- **智能诊断**: 基于 AgentScope 多智能体协作
- **流式体验**: 支持 token 级别的实时显示
- **完全开源**: 0 成本，所有组件均为开源
- **本地部署**: 数据私有，无需外网 API
- **中文优化**: 针对中文运维场景优化

## 🛠️ 技术栈

| 组件 | 技术选型 | 说明 |
|------|---------|------|
| **大模型** | Ollama + Qwen2-7B | 阿里开源中文大模型 |
| **智能体框架** | AgentScope | 微软开源多智能体框架 |
| **Web框架** | FastAPI + Uvicorn | 支持 SSE 和 WebSocket |
| **数据库** | PostgreSQL | 开源关系型数据库 |
| **向量数据库** | Chroma | 开源向量存储 |
| **搜索引擎** | Elasticsearch OSS | 开源搜索引擎 |
| **消息队列** | Apache Kafka | 开源消息中间件 |
| **缓存** | Redis | 开源内存数据库 |

## 📋 环境要求

### 推荐配置
- **CPU**: 8核以上（支持 AVX2 指令集）
- **内存**: 16GB 以上
- **存储**: 50GB SSD
- **显卡**: 可选 NVIDIA GPU（加速推理）

### 最小配置
- **CPU**: 4核
- **内存**: 8GB
- **存储**: 20GB

### 软件要求
- Docker & Docker Compose
- Python 3.9+
- Git

## 🚀 快速开始

### 1. 克隆项目
```bash
git clone <your-repo-url>
cd AIOperation
```

### 2. 启动基础服务
```bash
# 启动所有开源服务（首次运行需要下载大模型，约5-10分钟）
docker-compose up -d

# 查看服务状态
docker-compose ps

# 查看Ollama模型下载进度
docker-compose logs -f ollama
```

### 3. 安装Python依赖
```bash
# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt
```

### 4. 初始化数据库
```bash
# 数据库迁移
alembic upgrade head

# 创建测试数据（可选）
python scripts/init_data.py
```

### 5. 启动应用
```bash
# 开发模式启动
uvicorn main:app --host 0.0.0.0 --port 8000 --reload

# 或者使用脚本启动
python run.py
```

### 6. 验证安装
访问以下地址验证服务状态：

- **主应用**: http://localhost:8000
- **API文档**: http://localhost:8000/docs
- **健康检查**: http://localhost:8000/health
- **Kibana**: http://localhost:5601
- **Ollama**: http://localhost:11434

## 🧪 测试系统

### 测试大模型服务
```bash
curl -X POST http://localhost:11434/api/generate \
  -H "Content-Type: application/json" \
  -d '{
    "model": "qwen2:7b",
    "prompt": "你好，请介绍一下你自己",
    "stream": false
  }'
```

### 测试流式诊断接口
```bash
curl -X POST http://localhost:8000/api/v1/diagnosis/sessions \
  -H "Content-Type: application/json" \
  -d '{
    "problem_description": "服务器CPU使用率过高",
    "environment_info": {
      "system_type": "Linux",
      "version": "Ubuntu 20.04"
    }
  }'
```

## 📁 项目结构

```
AIOperation/
├── agents/                     # AgentScope 智能体定义
│   ├── diagnosis_agent.py      # 主诊断智能体
│   ├── execution_agent.py      # 执行智能体
│   ├── knowledge_agent.py      # 知识智能体
│   └── analysis_agent.py       # 分析智能体
├── api/                        # FastAPI 接口
│   ├── diagnosis.py            # 诊断相关接口
│   ├── websocket.py            # WebSocket 处理
│   └── streaming.py            # SSE 流式接口
├── services/                   # 业务服务层
│   ├── session_manager.py      # 会话管理
│   ├── knowledge_service.py    # 知识库服务
│   └── execution_service.py    # 执行服务
├── models/                     # 数据模型
├── config/                     # 配置文件
├── scripts/                    # 工具脚本
├── docker-compose.yml          # Docker 部署配置
├── requirements.txt            # Python 依赖
└── main.py                     # 应用入口
```

## 📖 使用说明

### 创建诊断会话
```python
import httpx

async def create_diagnosis_session():
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "http://localhost:8000/api/v1/diagnosis/sessions",
            json={
                "problem_description": "MySQL数据库连接超时",
                "environment_info": {
                    "system_type": "Linux",
                    "version": "CentOS 7"
                }
            }
        )
        return response.json()
```

### 流式诊断对话
```javascript
// 前端 SSE 连接示例
const eventSource = new EventSource('/api/v1/diagnosis/sessions/session_123/stream');

eventSource.addEventListener('thinking', (event) => {
    const data = JSON.parse(event.data);
    console.log('AI思考中:', data.message);
});

eventSource.addEventListener('token', (event) => {
    const data = JSON.parse(event.data);
    appendToken(data.content);  // 逐字显示
});

eventSource.addEventListener('action_plan', (event) => {
    const data = JSON.parse(event.data);
    renderActionPlan(data);  // 显示执行计划
});
```

## 🔧 配置说明

### 大模型配置
编辑 `config/agents_config.json`：

```json
{
  "agents": {
    "diagnosis_agent": {
      "model_type": "ollama",
      "model_name": "qwen2:7b",
      "api_base": "http://localhost:11434",
      "temperature": 0.7
    }
  }
}
```

### 数据库配置
编辑 `.env` 文件：

```env
DATABASE_URL=postgresql://user:pass@localhost:5432/diagnosis
REDIS_URL=redis://localhost:6379
ELASTICSEARCH_URL=http://localhost:9200
OLLAMA_BASE_URL=http://localhost:11434
```

## 🐛 故障排除

### 常见问题

**1. Ollama 模型下载缓慢**
```bash
# 使用国内镜像加速
export OLLAMA_HOST=https://ollama.your-mirror.com
docker-compose restart ollama
```

**2. 内存不足**
```bash
# 使用更小的模型
docker exec -it ollama ollama pull qwen2:1.5b
```

**3. 端口冲突**
```bash
# 检查端口占用
netstat -tulpn | grep :8000
# 修改 docker-compose.yml 中的端口映射
```

**4. ElasticSearch 启动失败**
```bash
# 增加虚拟内存限制
sudo sysctl -w vm.max_map_count=262144
```

## 🔄 开发模式

### 热重载开发
```bash
# 启动开发服务器
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# 监听文件变化
watchfiles 'uvicorn main:app --reload' .
```

### 调试模式
```bash
# 启用调试日志
export LOG_LEVEL=DEBUG
python main.py
```

## 📚 API 文档

启动服务后访问：
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## 🤝 贡献指南

1. Fork 项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 打开 Pull Request

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

## 🆘 获得帮助

- **GitHub Issues**: [提交问题](https://github.com/your-repo/issues)
- **讨论区**: [GitHub Discussions](https://github.com/your-repo/discussions)
- **文档**: [在线文档](https://your-docs-site.com)

## 🎯 路线图

- [x] 基础智能体框架
- [x] 流式输出支持
- [x] 完全开源部署
- [ ] 前端界面开发
- [ ] 更多大模型支持
- [ ] 插件系统
- [ ] 监控告警
- [ ] 多租户支持

---

**💡 提示**: 首次启动需要下载大模型文件（约4GB），请耐心等待。建议使用SSD存储以获得更好的性能。