# AI Operation 统一后端服务

## 📋 概述

本项目已将原本分离的8000端口和8003端口后端服务合并为统一的后端服务，运行在**8003端口**，并且**已完全移除认证机制**。

## 🎯 主要变更

### 1. 认证机制移除
- ✅ 移除所有JWT认证中间件
- ✅ 移除用户认证依赖（`get_current_user`）
- ✅ 所有API端点现在无需认证即可访问
- ✅ 用户ID统一使用 "anonymous"

### 2. 服务合并
- ✅ 8000端口功能（诊断、执行、会话等）合并到8003端口
- ✅ 8003端口原有功能（知识库、Ollama AI向量化）保留
- ✅ 统一的服务入口和配置

## 🚀 快速启动

### Windows 启动

```bash
# 方式1: 使用批处理文件
start_unified.bat

# 方式2: 使用Python脚本
python start_unified_backend.py
```

### Linux/Mac 启动

```bash
python3 start_unified_backend.py
```

### 直接启动

```bash
python -m uvicorn unified_backend:app --host 0.0.0.0 --port 8003 --reload
```

## 📊 服务信息

- **端口**: 8003
- **API文档**: http://localhost:8003/docs
- **健康检查**: http://localhost:8003/health
- **WebSocket**: ws://localhost:8003/api/v1/ws/*

## 🔧 主要功能

### 1. 诊断服务 (`/api/v1/diagnosis`)
- 创建诊断会话
- 流式诊断对话
- 会话管理

### 2. 执行服务 (`/api/v1/execution`)
- 任务执行
- 状态查询
- 执行历史

### 3. 知识库管理 (`/api/v1/knowledge`)
- 文档上传
- AI向量化处理（使用Ollama）
- 向量相似度搜索
- 文档管理

### 4. 会话管理 (`/api/v1/session`)
- 会话CRUD操作
- 上下文管理
- 消息历史

### 5. WebSocket实时通信 (`/api/v1/ws`)
- 实时诊断
- 执行状态推送

## 📁 项目结构

```
AIOperation/
├── unified_backend.py              # 统一后端服务主文件
├── start_unified_backend.py        # Python启动脚本
├── start_unified.bat               # Windows启动脚本
├── remove_auth.py                  # 认证移除脚本
├── backend/
│   └── app/
│       ├── api/
│       │   └── v1/                 # API路由（已移除认证）
│       │       ├── diagnosis.py    # 诊断API
│       │       ├── execution.py    # 执行API
│       │       ├── knowledge.py    # 知识库API
│       │       └── ...
│       ├── services/               # 业务服务
│       ├── models/                 # 数据模型
│       └── middleware/             # 中间件
├── frontend/                       # 前端应用
└── ...
```

## 🔄 迁移指南

### 从旧版本迁移

如果你之前使用的是8000端口或分离的服务：

1. **停止旧服务**
   ```bash
   # 停止所有旧的后端服务
   ```

2. **启动统一服务**
   ```bash
   python start_unified_backend.py
   ```

3. **更新前端配置**
   - 将API地址从 `http://localhost:8000` 改为 `http://localhost:8003`
   - 移除所有认证相关代码（token、headers等）

### API调用变更

**之前（需要认证）：**
```javascript
fetch('http://localhost:8000/api/v1/diagnosis/sessions', {
  headers: {
    'Authorization': `Bearer ${token}`
  }
})
```

**现在（无需认证）：**
```javascript
fetch('http://localhost:8003/api/v1/diagnosis/sessions')
```

## 🧪 测试

### 健康检查
```bash
curl http://localhost:8003/health
```

### 测试诊断API
```bash
curl -X POST http://localhost:8003/api/v1/diagnosis/sessions \
  -H "Content-Type: application/json" \
  -d '{"problem_description": "测试问题"}'
```

### 测试知识库API
```bash
curl http://localhost:8003/api/v1/knowledge/documents
```

## 📝 注意事项

1. **认证已移除**：所有API端点现在都是公开的，请勿在生产环境中直接使用
2. **端口变更**：所有服务现在统一使用8003端口
3. **用户ID**：系统内部使用 "anonymous" 作为默认用户ID
4. **数据兼容性**：旧的用户数据和会话数据可能需要迁移

## 🔍 故障排查

### 端口被占用
```bash
# Windows
netstat -ano | findstr :8003
taskkill /PID <PID> /F

# Linux/Mac
lsof -i :8003
kill -9 <PID>
```

### 数据库锁定
```bash
# 删除WAL文件
rm knowledge_base.db-wal knowledge_base.db-shm
```

### Ollama连接失败
```bash
# 确保Ollama服务运行
ollama serve

# 检查模型
ollama list
```

## 📚 相关文档

- [API文档](http://localhost:8003/docs)
- [ReDoc文档](http://localhost:8003/redoc)
- [原项目README](README.md)

## 🤝 贡献

欢迎提交Issue和Pull Request！

## 📄 许可证

本项目采用 MIT 许可证
