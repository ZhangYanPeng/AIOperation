# 服务合并实施指南

## 概述

将8000端口服务(main_server.py)和8003端口服务(backend/app/main.py)合并到统一的8003端口。

## 当前状态

### 8000端口服务(main_server.py)
- **认证系统**: 简化版,返回固定的admin用户
- **数据库**: PostgreSQL直连(asyncpg)
- **诊断API**: 基于数据库的会话管理
- **流式对话**: 支持SSE流式诊断响应
- **知识库集成**: 调用8003端口的知识库服务

### 8003端口服务(backend/app/main.py)
- **认证系统**: 完整的JWT认证、用户注册、令牌刷新
- **数据库**: SQLAlchemy异步ORM
- **诊断API**: 完整的诊断引擎和执行管理
- **知识库服务**: ChromaDB向量数据库
- **中间件**: 日志、限流、安全、性能监控等

## 已完成的工作

### 1. 核心组件创建 ✅

#### 知识库驱动架构(阶段2&3)
- ✅ 7个知识库文档(3,201行)
  - API解析规则(DNS, Ping, HTTP)
  - 诊断流程(网站访问故障)
  - 参数映射规则
  - 上下文管理指导
  - 错误处理策略

#### 核心Python组件
- ✅ `KnowledgeDrivenParser` - 智能API结果解析器(329行)
- ✅ `KnowledgeBasedContextManager` - 上下文管理器(378行)
- ✅ `DynamicDecisionTree` - 动态决策树引擎(421行)
- ✅ `KnowledgeDrivenDiagnosisEngine` - 完整诊断引擎(427行)

#### API整合
- ✅ `diagnosis_stream.py` - 流式诊断API(241行)
  - 整合了8000端口的流式对话功能
  - 使用新的知识库驱动诊断引擎
  - 支持SSE流式响应

### 2. 路由整合 ✅
- ✅ 更新`backend/app/api/v1/__init__.py`
- ✅ 注册流式诊断路由

## 待完成的工作

### 阶段1: 服务合并(剩余任务)

#### Task 1.4: 迁移会话管理功能
**状态**: PENDING

**需要迁移的功能**:
1. 会话状态存储(已有DiagnosisSession模型)
2. 上下文持久化(已完成)
3. 会话历史查询

**实施步骤**:
```python
# 已有的DiagnosisSession模型需要确保包含以下字段
class DiagnosisSession(Base):
    id: UUID
    user_id: UUID
    problem_description: str
    initial_context: Dict
    status: str  # active, completed, failed
    diagnosis_result: Optional[Dict]
    created_at: datetime
    updated_at: datetime
```

**验证**:
- [ ] 会话创建成功
- [ ] 会话状态正确更新
- [ ] 会话历史可查询

#### Task 1.5: 整合API路由
**状态**: PENDING

**需要统一的路由**:
1. ✅ `/api/v1/auth/login` - 已在8003端口
2. ✅ `/api/v1/auth/me` - 已在8003端口
3. ✅ `/api/v1/diagnosis/sessions` - 已整合
4. ✅ `/api/v1/diagnosis/sessions/{id}/stream-chat` - 已整合
5. 需要添加: `/health` - 统一健康检查

**实施步骤**:
1. 验证所有路由在8003端口可用
2. 更新前端配置指向8003端口
3. 停用8000端口服务

#### Task 1.6: 测试合并后的服务
**状态**: PENDING

**测试清单**:
- [ ] 用户认证(登录、注册、令牌刷新)
- [ ] 会话创建和管理
- [ ] 流式诊断对话
- [ ] 知识库检索
- [ ] Ollama集成
- [ ] 数据库持久化

### 阶段3: 移除硬编码(剩余任务)

#### Task 3.1: 移除硬编码判断逻辑
**状态**: PENDING

**需要清理的文件**:
1. `backend/app/api/v1/diagnosis.py` - 检查是否有if-else业务判断
2. `backend/app/services/diagnosis/*` - 旧的诊断逻辑
3. 其他可能包含硬编码的地方

**清理原则**:
- 所有业务决策逻辑应由知识库+Ollama驱动
- 代码中只保留框架逻辑(调用API、解析、存储等)
- 所有规则以自然语言形式存在于知识库

### 阶段4: 网管API简化

#### Task 4.1-4.3: 简化网管API接口
**状态**: PENDING

**目标**:
- 移除冗余参数
- 统一返回格式
- 更新API文档

**关键文件**:
- `enhanced_api_server_v2.py` - 网管API服务器
- 知识库文档需要相应更新

### 阶段5: 系统测试

#### Task 5.1-5.3: 端到端测试
**状态**: PENDING

**测试场景**:
1. Ollama知识库检索和决策能力
2. 完整的故障诊断流程
3. 验证零硬编码保证

## 部署清单

### 1. 环境准备
```bash
# 确保以下服务运行
- PostgreSQL (5432)
- Ollama (11434)
- ChromaDB向量数据库(通过8003端口)
- 网管API服务(9000端口)
```

### 2. 数据库初始化
```bash
# 运行数据库迁移
cd backend
alembic upgrade head

# 创建默认管理员用户(如果不存在)
python -c "from app.models.database import create_default_users; import asyncio; asyncio.run(create_default_users())"
```

### 3. 上传知识库文档
```bash
# 确保8003端口服务运行
cd scripts
python upload_knowledge_base.py
# 或
bash upload_knowledge_base.sh
```

### 4. 启动服务
```bash
# 启动8003端口服务
cd backend
uvicorn app.main:app --host 0.0.0.0 --port 8003 --reload
```

### 5. 验证服务
```bash
# 健康检查
curl http://localhost:8003/health

# API健康检查
curl http://localhost:8003/api/v1/health

# 测试登录
curl -X POST http://localhost:8003/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}'
```

## 迁移时间线

| 阶段 | 任务 | 预计时间 | 依赖 |
|------|------|----------|------|
| 阶段1 | Task 1.4 会话管理 | 2小时 | 数据库模型 |
| 阶段1 | Task 1.5 路由整合 | 1小时 | Task 1.4 |
| 阶段1 | Task 1.6 测试 | 3小时 | Task 1.5 |
| 阶段3 | Task 3.1 清理硬编码 | 4小时 | 阶段1完成 |
| 阶段4 | API简化 | 3小时 | 阶段3完成 |
| 阶段5 | 端到端测试 | 4小时 | 所有阶段完成 |
| **总计** | | **17小时** | |

## 风险和缓解措施

### 风险1: 服务切换期间的服务中断
**缓解**: 
- 使用蓝绿部署
- 保留8000端口服务作为回退

### 风险2: 数据库迁移失败
**缓解**:
- 提前备份数据库
- 使用事务性迁移

### 风险3: Ollama决策质量
**缓解**:
- 充分测试各种场景
- 优化知识库文档质量
- 调整Ollama提示词

## 验收标准

- [x] 所有知识库文档创建完成(7个文件,3,201行)
- [x] 核心组件实现完成(4个类,1,555行代码)
- [x] 流式诊断API整合完成
- [ ] 8000端口所有功能迁移到8003端口
- [ ] 所有API测试通过
- [ ] 端到端诊断流程测试通过
- [ ] 零硬编码验证通过
- [ ] 性能指标符合要求(响应时间<2s)

## 后续优化

1. **性能优化**
   - 知识库检索缓存
   - Ollama响应流式处理
   - 数据库查询优化

2. **功能增强**
   - 更多诊断类型支持
   - 诊断历史分析
   - 自动学习和规则优化

3. **监控和告警**
   - 诊断成功率监控
   - Ollama决策质量监控
   - 系统性能监控
