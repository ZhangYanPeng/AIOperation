# AI运维诊断系统 - 统一启动指南

## 🎉 后端服务已成功统一到8000端口

### 📋 系统概览

经过架构优化，系统现在使用统一的后端服务，简化了部署和维护：

- **前端**: 3000端口 (React应用)
- **后端**: 8000端口 (统一API服务)
- **服务文件**: `enhanced_api_server_v2.py`

### 🚀 快速启动

#### 1. 启动统一后端服务

```bash
# 方式一：使用统一启动脚本（推荐）
python start_unified.py

# 方式二：直接启动
python enhanced_api_server_v2.py
```

#### 2. 启动前端（可选）

```bash
cd frontend
npm start
```

### 📍 访问地址

- **后端API主页**: http://localhost:8000
- **API文档**: http://localhost:8000/docs
- **健康检查**: http://localhost:8000/health
- **知识库管理**: http://localhost:8000/api/v1/knowledge/
- **诊断会话**: http://localhost:8000/api/v1/diagnosis/
- **前端页面**: http://localhost:3000

### 🔧 功能特性

统一后端服务提供完整功能：

✅ **知识库管理**
- 文档上传、下载、删除
- 智能向量化搜索
- 分类和标签管理
- 文档预览和统计

✅ **诊断会话**
- 创建和管理诊断会话
- 流式AI诊断响应
- 会话历史记录
- WebSocket实时通信

✅ **AI分析**
- 集成Ollama qwen2:7b模型
- 智能文档分块
- 向量嵌入生成
- 模拟AI诊断响应

✅ **数据持久化**
- SQLite数据库存储
- 文档和分块管理
- 会话状态保存

### 🧪 验证服务

运行集成测试以验证所有功能：

```bash
python test_integration.py
```

测试覆盖：
- 健康检查
- 知识库API
- 诊断API  
- 前端配置

### 📊 架构简化成果

**之前**: 混乱的多服务架构
- 8000端口：主后端服务
- 8001端口：知识库API服务  
- 8003端口：增强版API服务
- 8005端口：简单API服务

**现在**: 统一的单服务架构
- 8000端口：统一后端服务（包含所有功能）

### 🗑️ 清理的文件

以下冗余的后端服务文件已删除：
- `enhanced_api_server.py`
- `simple_knowledge_api.py`
- `main_server.py`
- `unified_backend.py`
- `start_full_backend.py`
- `start_simple_backend.py`
- `start_unified_backend.py`
- `start_unified_simple.py`
- `start_text_to_interface_system.py`
- `start_main.py`

### 💡 使用建议

1. **开发环境**: 使用 `python start_unified.py` 启动服务
2. **生产环境**: 可以直接使用 `python enhanced_api_server_v2.py`
3. **前端开发**: 确保前端配置指向8000端口
4. **API测试**: 使用 http://localhost:8000/docs 进行接口调试

### 🔍 故障排除

如果遇到端口冲突：
1. 检查8000端口是否被占用：`netstat -ano | findstr :8000`
2. 停止占用进程或修改配置文件中的端口

如果API调用失败：
1. 确认后端服务正常运行
2. 检查防火墙设置
3. 验证前端配置文件中的API地址

---

**完成时间**: 2025-10-13
**版本**: 统一架构 v3.0.0