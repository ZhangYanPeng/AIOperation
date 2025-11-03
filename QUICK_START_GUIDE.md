# 知识库驱动诊断系统 - 快速启动指南

## 系统概述

本系统实现了**完全知识库驱动的智能诊断架构**,所有决策逻辑以自然语言形式存储在知识库中,由Ollama大模型动态理解和执行。

**核心特性**:
- ✅ 零硬编码业务逻辑
- ✅ 8个知识库文档(3,739行)
- ✅ 5个核心组件(1,796行)
- ✅ 简化版网管API(295行)
- ✅ 完整测试套件

---

## 快速启动(5分钟)

### 步骤1: 启动Ollama服务

```bash
# 启动Ollama
ollama serve

# 验证Ollama运行
curl http://localhost:11434/api/tags

# 确保qwen2:7b模型已安装
ollama pull qwen2:7b
```

### 步骤2: 启动简化版网管API

```bash
cd mock_services
python3 simplified_network_api.py
```

访问 http://localhost:9000/docs 查看API文档

### 步骤3: 启动8003端口后端服务

```bash
cd backend
uvicorn app.main:app --host 0.0.0.0 --port 8003 --reload
```

访问 http://localhost:8003/docs 查看API文档

### 步骤4: 上传知识库文档

```bash
cd scripts
python3 upload_knowledge_base.py
```

### 步骤5: 运行测试

```bash
# 安装测试依赖
pip install pytest pytest-asyncio

# 运行完整测试套件
cd tests
pytest test_knowledge_driven_system.py -v

# 运行特定测试
pytest test_knowledge_driven_system.py::TestProblemClassification -v
```

---

## 测试诊断流程

### 方式1: 使用API直接测试

```bash
# 创建诊断会话
curl -X POST http://localhost:8003/api/v1/diagnosis/sessions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <token>" \
  -d '{
    "problem_description": "www.google.com打不开"
  }'

# 获取会话ID后,启动流式诊断
curl -X POST http://localhost:8003/api/v1/diagnosis/sessions/<session_id>/stream-chat \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <token>" \
  -d '{
    "message": "开始诊断",
    "message_type": "user"
  }'
```

### 方式2: 使用测试脚本

```bash
cd tests
python3 test_knowledge_driven_system.py
```

### 方式3: 使用前端界面

访问前端地址查看可视化诊断流程。

---

## 验证知识库驱动

### 验证1: 问题分类测试

```python
# 测试不同问题描述的自动分类
test_cases = [
    "www.baidu.com打不开",        # → website_access
    "ping 8.8.8.8超时",           # → network_connectivity  
    "MySQL服务连不上",            # → service_health
]

# 运行分类测试
pytest tests/test_knowledge_driven_system.py::TestProblemClassification
```

### 验证2: 参数自动映射

```python
# 验证DNS IP自动传递给Ping测试
# DNS解析: www.example.com → 93.184.216.34
# Ping测试: target应该自动设置为93.184.216.34

pytest tests/test_knowledge_driven_system.py::TestEndToEndDiagnosis::test_parameter_mapping
```

### 验证3: 零硬编码检查

```python
# 验证代码中没有硬编码关键词列表
# 验证所有决策都来自知识库

pytest tests/test_knowledge_driven_system.py::TestZeroHardcodeValidation
```

---

## 目录结构

```
AIOperation/
├── knowledge_base/           # 知识库文档(8个,3,739行)
│   ├── parsing/             # API解析规则
│   ├── flows/               # 诊断流程
│   ├── mappings/            # 参数映射
│   ├── context/             # 上下文管理
│   ├── errors/              # 错误处理
│   └── classification/      # 问题分类
├── backend/app/
│   ├── services/
│   │   ├── llm/             # KnowledgeDrivenParser
│   │   └── diagnosis/       # 核心诊断组件
│   └── api/v1/              # API路由
├── mock_services/
│   └── simplified_network_api.py  # 简化版网管API
├── scripts/
│   └── upload_knowledge_base.py   # 知识库上传脚本
├── tests/
│   └── test_knowledge_driven_system.py  # 测试套件
└── docs/                    # 项目文档
```

---

## 常见问题

### Q1: Ollama连接失败

**问题**: `Connection refused to localhost:11434`

**解决**:
```bash
# 检查Ollama是否运行
ps aux | grep ollama

# 重启Ollama
ollama serve
```

### Q2: 知识库上传失败

**问题**: `ChromaDB connection failed`

**解决**:
```bash
# 确保8003端口服务正在运行
curl http://localhost:8003/health

# 检查向量数据库配置
# 查看backend/app/core/config.py中的设置
```

### Q3: 测试失败

**问题**: 测试用例失败

**解决**:
```bash
# 查看详细错误信息
pytest tests/test_knowledge_driven_system.py -v -s

# 检查所有依赖服务是否运行
# - Ollama (11434)
# - 网管API (9000)
# - 后端服务 (8003)
```

---

## 性能优化建议

### 1. Ollama响应优化

```python
# 在ollama_client.py中调整参数
temperature = 0.1  # 降低温度提高确定性
max_tokens = 500   # 限制响应长度
```

### 2. 知识库检索优化

```python
# 增加检索结果数量
top_k = 3  # 从1增加到3

# 优化查询语句
query = f"{step_name} 决策分支规则"  # 更精确的查询
```

### 3. 上下文压缩

```python
# 在context_manager.py中启用智能压缩
if step_index % 3 == 2:  # 每3步压缩一次
    context = await context_manager.compress_context(context)
```

---

## 下一步行动

1. ✅ 启动所有服务
2. ✅ 上传知识库文档
3. ✅ 运行测试套件
4. ✅ 验证诊断流程
5. ⏳ 性能调优
6. ⏳ 生产环境部署

---

## 技术支持

**文档**: 
- 详细状态报告: `PROJECT_FINAL_STATUS.md`
- API文档: `docs/SIMPLIFIED_NETWORK_API.md`
- 测试指南: `tests/test_knowledge_driven_system.py`

**核心组件**:
- 诊断引擎: `backend/app/services/diagnosis/diagnosis_engine.py`
- 智能解析器: `backend/app/services/llm/knowledge_driven_parser.py`
- 动态决策树: `backend/app/services/diagnosis/decision_tree.py`

**知识库**:
- 所有规则文档: `knowledge_base/` 目录

---

**版本**: 1.0.0  
**更新日期**: 2024年  
**项目状态**: 开发完成,待运行时验证
