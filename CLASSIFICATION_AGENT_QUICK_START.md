# 问题分类智能体快速开始指南

## 概述

问题分类智能体是智能诊断系统的入口智能体，负责自动识别用户问题类型并路由到相应的知识库和智能体。

## 快速部署

### 1. 启动Elasticsearch

```bash
# 确保Elasticsearch正在运行
docker-compose up -d elasticsearch

# 验证Elasticsearch状态
curl http://localhost:9200/_cluster/health
```

### 2. 运行数据迁移

```bash
cd backend
python scripts/migrate_to_elasticsearch.py
```

预期输出:
```
============================================================
知识库数据迁移工具
============================================================
SQLite数据库: /data/workspace/AIOperation/knowledge_base.db
目标: Elasticsearch
============================================================

开始迁移...
步骤1: 创建Elasticsearch索引
步骤2: 迁移知识库文档
步骤3: 迁移知识库分片
步骤4: 迁移分类规则
步骤5: 迁移智能体映射

============================================================
迁移完成!
============================================================
✅ 文档迁移: XX
✅ 分片迁移: XX
✅ 分类规则: 3
✅ 智能体映射: 5
============================================================
```

### 3. 启动后端服务

```bash
# 方法1: 使用启动脚本
python start_backend.py

# 方法2: 使用uvicorn
uvicorn app.main:app --host 0.0.0.0 --port 8003 --reload
```

### 4. 验证服务

```bash
# 健康检查
curl http://localhost:8003/api/v1/classification/health

# 预期响应
{
  "code": 200,
  "message": "分类服务运行正常",
  "data": {
    "service": "classification",
    "status": "healthy",
    "timestamp": "2024-01-15T10:30:00"
  }
}
```

## 快速测试

### 测试1: 网站访问故障分类

```bash
curl -X POST http://localhost:8003/api/v1/classification/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "problem_description": "www.google.com打不开"
  }'
```

**预期响应**:
```json
{
  "diagnosis_type": "website_access",
  "target_category": "DIAGNOSIS_KNOWLEDGE",
  "parameters": {
    "domain": "www.google.com"
  },
  "confidence": 0.95,
  "reasoning": "问题描述包含域名'www.google.com'和访问相关问题",
  "suggested_agent": "diagnosis_agent",
  "timestamp": "2024-01-15T10:30:00"
}
```

### 测试2: 网络连通性分类

```bash
curl -X POST http://localhost:8003/api/v1/classification/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "problem_description": "ping 8.8.8.8超时"
  }'
```

**预期响应**:
```json
{
  "diagnosis_type": "network_connectivity",
  "target_category": "DIAGNOSIS_KNOWLEDGE",
  "parameters": {
    "target": "8.8.8.8"
  },
  "confidence": 0.90,
  "reasoning": "问题描述包含IP地址'8.8.8.8'",
  "suggested_agent": "diagnosis_agent",
  "timestamp": "2024-01-15T10:30:00"
}
```

### 测试3: 服务健康检查分类

```bash
curl -X POST http://localhost:8003/api/v1/classification/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "problem_description": "MySQL服务连不上"
  }'
```

**预期响应**:
```json
{
  "diagnosis_type": "service_health",
  "target_category": "DIAGNOSIS_KNOWLEDGE",
  "parameters": {
    "service_name": "mysql"
  },
  "confidence": 0.85,
  "reasoning": "问题描述包含服务信息",
  "suggested_agent": "diagnosis_agent",
  "timestamp": "2024-01-15T10:30:00"
}
```

## 运行测试套件

```bash
cd tests
pytest test_classification_agent.py -v -s
```

**预期输出**:
```
============================================================ test session starts =============
collected 11 items

test_classification_agent.py::TestIntentAnalysisModule::test_website_access_classification PASSED
test_classification_agent.py::TestIntentAnalysisModule::test_network_connectivity_classification PASSED
test_classification_agent.py::TestIntentAnalysisModule::test_service_health_classification PASSED
test_classification_agent.py::TestIntentAnalysisModule::test_general_diagnosis_classification PASSED
test_classification_agent.py::TestIntentAnalysisModule::test_domain_extraction PASSED
test_classification_agent.py::TestIntentAnalysisModule::test_ip_extraction PASSED
test_classification_agent.py::TestIntentAnalysisModule::test_service_extraction PASSED
test_classification_agent.py::TestClassificationAgent::test_agent_initialization PASSED
test_classification_agent.py::TestClassificationAgent::test_process_message PASSED
test_classification_agent.py::TestClassificationAgent::test_routing_generation PASSED
test_classification_agent.py::test_full_classification_workflow PASSED

============================================================ 11 passed in 2.5s ==============
```

## API端点概览

| 端点 | 方法 | 描述 | 示例 |
|------|------|------|------|
| `/api/v1/classification/analyze` | POST | 问题分类分析 | 见上方示例 |
| `/api/v1/classification/route` | POST | 生成路由信息 | - |
| `/api/v1/classification/rules` | GET | 获取分类规则 | `curl http://localhost:8003/api/v1/classification/rules` |
| `/api/v1/classification/types` | GET | 获取诊断类型 | `curl http://localhost:8003/api/v1/classification/types` |
| `/api/v1/classification/health` | GET | 健康检查 | `curl http://localhost:8003/api/v1/classification/health` |

## 常见问题

### Q1: Elasticsearch连接失败

**问题**: 启动服务时提示无法连接到Elasticsearch

**解决**:
```bash
# 检查Elasticsearch状态
docker-compose ps elasticsearch

# 查看日志
docker-compose logs elasticsearch

# 重启Elasticsearch
docker-compose restart elasticsearch
```

### Q2: 分类置信度过低

**问题**: 分类结果置信度总是很低

**解决**:
1. 检查问题描述是否足够明确
2. 添加更多关键信息（域名、IP、服务名）
3. 启用LLM增强分类

### Q3: 参数提取不准确

**问题**: 域名或IP提取错误

**解决**:
1. 检查正则表达式规则
2. 更新品牌映射表
3. 提供更标准的输入格式

## 集成示例

### Python集成

```python
import requests

def classify_problem(description):
    """分类用户问题"""
    response = requests.post(
        "http://localhost:8003/api/v1/classification/analyze",
        json={"problem_description": description}
    )
    return response.json()

# 使用示例
result = classify_problem("www.baidu.com打不开")
print(f"诊断类型: {result['diagnosis_type']}")
print(f"目标智能体: {result['suggested_agent']}")
print(f"参数: {result['parameters']}")
```

### JavaScript集成

```javascript
async function classifyProblem(description) {
  const response = await fetch(
    'http://localhost:8003/api/v1/classification/analyze',
    {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({problem_description: description})
    }
  );
  return response.json();
}

// 使用示例
const result = await classifyProblem('www.baidu.com打不开');
console.log('诊断类型:', result.diagnosis_type);
console.log('目标智能体:', result.suggested_agent);
```

### 智能体内部集成

```python
from agents.classification_agent import ClassificationAgent

# 创建智能体实例
agent = ClassificationAgent()

# 分析问题
result = await agent.intent_analyzer.analyze_intent(
    "www.google.com打不开"
)

# 生成路由
routing = agent.route_to_knowledge_base(result)

print(f"目标智能体: {routing.target_agent}")
print(f"知识库分类: {routing.knowledge_category}")
```

## 性能优化建议

### 1. 启用缓存

```python
# 在配置中启用Redis缓存
ENABLE_CLASSIFICATION_CACHE = True
CACHE_TTL = 3600  # 1小时
```

### 2. 批量分类

```python
# 批量处理多个问题
problems = [
    "www.google.com打不开",
    "ping 8.8.8.8超时",
    "MySQL服务连接失败"
]

# 使用批量接口（待实现）
results = await classify_batch(problems)
```

### 3. 异步处理

```python
import asyncio

# 异步分类
async def async_classify(description):
    agent = ClassificationAgent()
    return await agent.intent_analyzer.analyze_intent(description)

# 并发处理
results = await asyncio.gather(
    async_classify("问题1"),
    async_classify("问题2"),
    async_classify("问题3")
)
```

## 下一步

1. **查看完整文档**: `CLASSIFICATION_AGENT_IMPLEMENTATION_REPORT.md`
2. **运行完整测试**: `pytest tests/test_classification_agent.py -v`
3. **集成到前端**: 参考API文档
4. **自定义分类规则**: 通过API添加新规则
5. **启用LLM增强**: 配置Ollama服务

## 支持

遇到问题或需要帮助？

- 查看实施报告: `CLASSIFICATION_AGENT_IMPLEMENTATION_REPORT.md`
- 查看API文档: `http://localhost:8003/docs`
- 运行测试: `pytest tests/test_classification_agent.py`
- 查看日志: 检查应用日志输出

---

**版本**: 1.0.0  
**最后更新**: 2024-01-15  
**维护者**: AI Operation System Team
