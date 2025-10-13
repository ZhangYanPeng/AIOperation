# 快速启动指南 - 统一后端服务

## 🚀 一分钟快速开始

### 1. 启动服务

#### Windows
```bash
start_unified.bat
```

或者

```bash
python start_unified_simple.py
```

#### Linux/Mac
```bash
python3 start_unified_simple.py
```

### 2. 验证服务

打开浏览器访问：
- **API文档**: http://localhost:8003/docs
- **健康检查**: http://localhost:8003/health

### 3. 测试API（无需认证）

```bash
# 健康检查
curl http://localhost:8003/health

# 获取诊断会话列表
curl http://localhost:8003/api/v1/diagnosis/sessions

# 获取知识库文档列表
curl http://localhost:8003/api/v1/knowledge/documents
```

## 📝 重要变更

### ✅ 已完成
- ✅ 移除所有认证机制
- ✅ 合并8000和8003端口功能到8003
- ✅ 所有API现在无需认证即可访问

### ⚠️ 注意
- 所有API端点现在是**公开的**
- 用户ID统一为`"anonymous"`
- **不要在生产环境使用**（无认证）

## 🔧 故障排查

### 问题1: 端口被占用
```bash
# 查看端口占用
netstat -ano | findstr :8003

# 终止占用进程（Windows）
taskkill /PID <PID> /F
```

### 问题2: 服务无法启动
1. 确保Python虚拟环境已激活
2. 检查依赖是否安装：`pip install -r requirements.txt`
3. 确保Ollama服务运行（如使用知识库功能）

### 问题3: 数据库锁定
```bash
# 删除WAL文件
rm knowledge_base.db-wal knowledge_base.db-shm
```

## 📚 更多文档

- [完整整合报告](BACKEND_INTEGRATION_REPORT.md)
- [统一后端README](UNIFIED_BACKEND_README.md)
- [API文档](http://localhost:8003/docs)
