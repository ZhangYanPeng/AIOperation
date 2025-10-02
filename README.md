# 运维智能诊断系统

基于 FastAPI + AgentScope 的智能运维诊断系统，支持对话式故障诊断和自动化执行。

## ✨ 特性

- 🤖 **智能对话诊断**: 基于大语言模型的自然语言故障诊断
- 🔄 **流式响应**: 实时流式输出，提供即时反馈
- 🎯 **多智能体协作**: 诊断、执行、知识、分析智能体协同工作
- 📊 **实时通信**: WebSocket支持，实时状态更新
- 🗄️ **完整数据管理**: PostgreSQL + Redis + Chroma向量数据库
- 🐳 **容器化部署**: Docker Compose一键部署
- 🎨 **现代化界面**: React + Ant Design响应式前端

## 🛠 技术栈

### 后端技术栈
- **Web框架**: FastAPI + Uvicorn
- **智能体框架**: AgentScope（自研多智能体架构）
- **大模型**: Ollama + Qwen2/Llama3（完全本地化）
- **数据库**: PostgreSQL + Redis + Chroma
- **消息队列**: Apache Kafka
- **搜索引擎**: Elasticsearch OSS

### 前端技术栈
- **框架**: React 18 + TypeScript
- **UI组件**: Ant Design 5.x
- **HTTP客户端**: Axios
- **实时通信**: WebSocket + EventSource

## 🚀 快速开始

### 环境要求

- Python 3.11+
- Docker & Docker Compose
- Node.js 18+ (可选，用于前端开发)

### 1. 克隆项目

```bash
git clone <repository-url>
cd AIOperation
```

### 2. 快速测试

运行自动化测试脚本检查环境：

```bash
./scripts/test.sh
```

### 3. 使用Docker Compose启动（推荐）

```bash
# 启动所有服务
docker-compose up -d

# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f backend
```

### 4. 开发环境启动

#### 启动基础服务
```bash
# 启动数据库等基础服务
docker-compose -f docker-compose.dev.yml up -d
```

#### 启动后端服务
```bash
cd backend

# 创建虚拟环境
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# 或 venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt

# 启动服务
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

#### 启动前端服务（可选）
```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm start
```

### 5. 访问应用

- **前端界面**: http://localhost:3000
- **后端API**: http://localhost:8000
- **API文档**: http://localhost:8000/docs
- **WebSocket**: ws://localhost:8000/api/v1/ws/diagnosis/{session_id}

### 6. 默认账户

系统预置了以下测试账户：

- **管理员**: `admin` / `admin123`
- **普通用户**: `user` / `user123`

## 📖 使用指南

### 创建诊断会话

1. 登录系统后，点击"新建诊断会话"
2. 详细描述遇到的问题
3. 系统将自动分析并提供诊断建议
4. 跟随系统建议执行诊断步骤
5. 提交执行结果获取进一步分析

### API使用示例

```python
import requests

# 登录获取token
response = requests.post('http://localhost:8000/api/v1/auth/login', json={
    'username': 'admin',
    'password': 'admin123'
})
token = response.json()['data']['access_token']

# 创建诊断会话
headers = {'Authorization': f'Bearer {token}'}
response = requests.post(
    'http://localhost:8000/api/v1/diagnosis/sessions',
    headers=headers,
    json={'problem_description': '服务器CPU使用率过高'}
)
session_id = response.json()['data']['id']
print(f'会话创建成功: {session_id}')
```

### WebSocket使用示例

```javascript
const ws = new WebSocket(`ws://localhost:8000/api/v1/ws/diagnosis/${sessionId}?token=${token}`);

ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    console.log('收到消息:', data);
};

ws.send(JSON.stringify({
    type: 'diagnosis_request',
    content: '请检查系统负载情况',
    context: {}
}));
```

## 🏗 系统架构

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   React前端     │────│   FastAPI后端   │────│   智能体集群     │
│                 │    │                 │    │                 │
│ • 用户界面      │    │ • REST API     │    │ • 诊断智能体    │
│ • WebSocket通信 │    │ • WebSocket服务 │    │ • 执行智能体    │
│ • 状态管理      │    │ • 认证授权      │    │ • 知识智能体    │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         └───────────────────────┼───────────────────────┘
                                 │
                ┌────────────────┴────────────────┐
                │           数据层                │
                │                                 │
  ┌─────────────┼─────────────┬─────────────┬─────┴─────────────┐
  │             │             │             │                   │
┌─▼──┐    ┌────▼───┐    ┌────▼───┐    ┌───▼────┐       ┌─────▼─────┐
│PG  │    │ Redis  │    │Chroma  │    │ Kafka  │  ...  │  Ollama   │
│DB  │    │ 缓存   │    │向量DB  │    │消息队列 │       │  大模型   │
└────┘    └────────┘    └────────┘    └────────┘       └───────────┘
```

## 🔧 配置说明

主要配置文件位于 `backend/.env`，包含以下配置项：

```bash
# 数据库配置
DATABASE_URL=postgresql+asyncpg://postgres:password@localhost:5432/ai_operation

# 大模型配置
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_DEFAULT_MODEL=qwen2:7b

# JWT配置
JWT_SECRET_KEY=your-secret-key
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=60

# 其他配置项...
```

## 🧪 开发指南

### 添加新的智能体

1. 继承 `BaseAgent` 类
2. 实现 `process_message` 和 `execute_task` 方法
3. 在 `AgentCoordinator` 中注册

```python
from agents.base_agent import BaseAgent, AgentRole

class CustomAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            agent_id="custom_agent",
            role=AgentRole.ANALYSIS,
            name="自定义智能体"
        )
    
    async def process_message(self, message):
        # 实现消息处理逻辑
        pass
        
    async def execute_task(self, task):
        # 实现任务执行逻辑
        pass
```

### 添加新的API接口

1. 在 `app/api/v1/` 下创建新的路由文件
2. 定义相应的 Pydantic 模型
3. 在 `app/api/v1/__init__.py` 中注册路由

### 运行测试

```bash
cd backend
pytest tests/ -v
```

## 📚 API文档

启动服务后访问以下地址查看完整API文档：

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## 🐳 部署指南

### 生产环境部署

1. 修改环境配置文件
2. 构建生产镜像
3. 使用Docker Compose部署

```bash
# 生产环境部署
docker-compose up -d

# 查看服务状态
docker-compose ps

# 备份数据
./scripts/backup.sh
```

### 扩展部署

支持水平扩展，可以启动多个后端实例：

```bash
docker-compose up -d --scale backend=3
```

## 🔍 故障排除

### 常见问题

1. **数据库连接失败**
   ```bash
   # 检查PostgreSQL服务
   docker-compose exec postgres pg_isready
   ```

2. **大模型服务不可用**
   ```bash
   # 检查Ollama服务
   curl http://localhost:11434/api/tags
   ```

3. **前端无法连接后端**
   - 检查CORS配置
   - 确认API端口正确

### 日志查看

```bash
# 查看后端日志
docker-compose logs -f backend

# 查看数据库日志
docker-compose logs -f postgres

# 查看所有服务日志
docker-compose logs -f
```

## 🤝 贡献指南

1. Fork 项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 创建 Pull Request

## 📄 许可证

MIT License - 详见 [LICENSE](LICENSE) 文件

## 🙏 致谢

- [FastAPI](https://fastapi.tiangolo.com/) - 现代高性能Web框架
- [Ollama](https://ollama.ai/) - 本地大模型运行环境
- [Ant Design](https://ant.design/) - 企业级UI设计语言
- [React](https://react.dev/) - 用户界面构建库

## 📞 支持

如有问题或建议，请：

- 创建 [GitHub Issue](https://github.com/your-repo/issues)
- 查看 [项目文档](./docs/)
- 联系开发团队

---

⭐ 如果这个项目对您有帮助，请给个Star支持一下！