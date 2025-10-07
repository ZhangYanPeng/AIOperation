# 运维智能诊断系统后端开发设计文档

## 1. 概述

基于运维智能诊断系统概要设计文档，本文档详细定义后端系统的技术实现方案。系统采用 FastAPI + AgentScope 架构，支持完全开源的技术栈，实现智能对话式故障诊断功能。

### 1.1 技术栈选择

- **Web框架**: FastAPI + Uvicorn（支持SSE和WebSocket）
- **智能体框架**: AgentScope（MIT开源许可证）
- **大模型**: Ollama + Qwen2/Llama3（完全免费本地部署）
- **数据库**: PostgreSQL（开源关系数据库）
- **向量数据库**: Chroma（开源向量存储）
- **消息队列**: Apache Kafka（开源消息中间件）
- **缓存**: Redis（开源内存数据库）
- **搜索引擎**: Elasticsearch OSS 7.17（开源版本）

### 1.2 核心功能模块

- 智能对话诊断模块
- 流式响应处理模块
- 多智能体协作模块
- 执行引擎模块
- 知识库管理模块
- 用户认证授权模块
- WebSocket实时通信模块

## 2. 系统架构设计

### 2.1 整体架构图

```mermaid
graph TB
    A[前端应用] --> B[Nginx反向代理]
    B --> C[FastAPI应用]
    C --> D[AgentScope智能体]
    C --> E[数据库层]
    C --> F[缓存层]
    C --> G[消息队列]
    C --> H[向量数据库]
    C --> I[搜索引擎]
    
    D --> J[Ollama大模型服务]
    E --> K[PostgreSQL]
    F --> L[Redis]
    G --> M[Kafka]
    H --> N[Chroma]
    I --> O[Elasticsearch OSS]
    
    subgraph "智能体集群"
    D1[诊断智能体]
    D2[执行智能体] 
    D3[知识智能体]
    D4[分析智能体]
    end
    
    D --> D1
    D --> D2
    D --> D3
    D --> D4
```

### 2.2 服务层次架构

```mermaid
graph TB
    A[API网关层] --> B[业务服务层]
    B --> C[数据访问层]
    B --> D[智能体服务层]
    B --> E[消息服务层]
    
    subgraph "API网关层"
    A1[路由管理]
    A2[认证授权]
    A3[限流熔断]
    A4[响应缓存]
    end
    
    subgraph "业务服务层"
    B1[诊断会话服务]
    B2[知识库服务]
    B3[执行引擎服务]
    B4[用户管理服务]
    end
    
    subgraph "数据访问层" 
    C1[关系数据访问]
    C2[向量数据访问]
    C3[缓存数据访问]
    C4[搜索数据访问]
    end
    
    A --> A1
    A --> A2
    A --> A3
    A --> A4
    
    B --> B1
    B --> B2
    B --> B3
    B --> B4
    
    C --> C1
    C --> C2
    C --> C3
    C --> C4
```

## 3. 数据模型设计

### 3.1 核心数据表结构

| 表名 | 描述 | 主要字段 |
|------|------|----------|
| diagnosis_sessions | 诊断会话主表 | session_id, user_id, problem_description, status, created_at |
| session_messages | 会话消息记录表 | message_id, session_id, message_type, content, created_at |
| execution_steps | 执行步骤表 | step_id, session_id, description, action_type, status |
| users | 用户信息表 | user_id, username, password_hash, role, permissions |
| knowledge_documents | 知识库文档表 | document_id, title, content, category, tags |
| knowledge_chunks | 知识库分片表 | chunk_id, document_id, content, vector_embedding |
| execution_tasks | 执行任务表 | task_id, session_id, command, target_host, status |

### 3.2 数据关系图

```mermaid
erDiagram
    USERS ||--o{ DIAGNOSIS_SESSIONS : creates
    DIAGNOSIS_SESSIONS ||--o{ SESSION_MESSAGES : contains
    DIAGNOSIS_SESSIONS ||--o{ EXECUTION_STEPS : includes
    EXECUTION_STEPS ||--o{ EXECUTION_TASKS : generates
    KNOWLEDGE_DOCUMENTS ||--o{ KNOWLEDGE_CHUNKS : splits_into
    
    USERS {
        varchar user_id PK
        varchar username
        varchar password_hash
        varchar role
        json permissions
        timestamp created_at
    }
    
    DIAGNOSIS_SESSIONS {
        varchar session_id PK
        varchar user_id FK
        text problem_description
        json initial_context
        varchar status
        timestamp created_at
        timestamp updated_at
    }
    
    SESSION_MESSAGES {
        varchar message_id PK
        varchar session_id FK
        varchar message_type
        json content
        json metadata
        timestamp created_at
    }
    
    EXECUTION_STEPS {
        varchar step_id PK
        varchar session_id FK
        integer step_sequence
        text description
        varchar action_type
        json action_config
        json execution_result
        varchar status
        timestamp created_at
    }
```

## 4. API接口设计

### 4.1 接口规范

#### 4.1.1 通用响应格式

所有API接口都遵循统一的响应格式：

| 字段 | 类型 | 描述 |
|------|------|------|
| code | Integer | 状态码（200=成功，其他=失败）|
| message | String | 响应消息 |
| data | Object | 业务数据 |
| timestamp | String | 响应时间戳 |
| request_id | String | 请求追踪ID |

#### 4.1.2 错误码定义

| 错误码 | 描述 | 场景 |
|--------|------|------|
| 200 | 成功 | 请求正常处理 |
| 400 | 请求参数错误 | 参数校验失败 |
| 401 | 未授权 | Token无效或过期 |
| 403 | 权限不足 | 无访问权限 |
| 404 | 资源不存在 | 会话或文档不存在 |
| 429 | 请求过于频繁 | 触发限流 |
| 500 | 系统内部错误 | 服务器异常 |
| 503 | 服务不可用 | 大模型服务异常 |

### 4.2 核心接口定义

#### 4.2.1 用户认证接口

**用户登录**
- **接口路径**: `POST /api/v1/auth/login`
- **请求参数**: username, password, captcha_code
- **响应数据**: access_token, refresh_token, user_info, expires_in
- **业务逻辑**: 验证用户凭证，生成JWT Token，记录登录日志

**Token刷新**
- **接口路径**: `POST /api/v1/auth/refresh`
- **请求头**: Authorization: Bearer {refresh_token}
- **响应数据**: 新的access_token和过期时间
- **业务逻辑**: 验证refresh_token有效性，生成新的访问令牌

#### 4.2.2 诊断会话接口

**创建诊断会话**
- **接口路径**: `POST /api/v1/diagnosis/sessions`
- **请求参数**: problem_description, environment_info, session_config
- **响应数据**: session_id, initial_thoughts, next_steps
- **业务逻辑**: 创建会话记录，调用智能体生成初始分析，返回执行建议

**流式诊断对话**
- **接口路径**: `POST /api/v1/diagnosis/sessions/{session_id}/stream`
- **请求类型**: SSE (Server-Sent Events)
- **响应格式**: 流式事件推送（thinking, token, action_plan, complete）
- **业务逻辑**: 实时调用AgentScope多智能体，流式返回分析结果

**提交执行反馈**
- **接口路径**: `POST /api/v1/diagnosis/sessions/{session_id}/feedback`
- **请求参数**: step_id, execution_type, execution_result
- **响应数据**: updated_thoughts, next_steps
- **业务逻辑**: 记录执行结果，调用智能体调整诊断策略

#### 4.2.3 知识库管理接口

**上传文档**
- **接口路径**: `POST /api/v1/knowledge/documents`
- **请求类型**: multipart/form-data
- **请求参数**: file, document_type, category, tags
- **响应数据**: document_id, status, estimated_completion_time
- **业务逻辑**: 保存文档，异步向量化处理，更新知识库索引

**查询知识库**
- **接口路径**: `GET /api/v1/knowledge/documents`
- **请求参数**: category, tags, page, size, query
- **响应数据**: documents列表, total_count, 分页信息
- **业务逻辑**: 支持分类、标签过滤和全文搜索

#### 4.2.4 执行引擎接口

**提交手动执行任务**
- **接口路径**: `POST /api/v1/execution/manual`
- **请求参数**: session_id, step_id, command, target_host
- **响应数据**: execution_id, status, estimated_duration
- **业务逻辑**: 创建执行任务，加入消息队列，返回任务ID

**获取执行结果**
- **接口路径**: `GET /api/v1/execution/{execution_id}/result`
- **响应数据**: execution_id, status, result, error_message
- **业务逻辑**: 查询任务状态和执行结果，支持轮询和WebSocket推送

### 4.3 WebSocket实时通信接口

#### 4.3.1 会话状态推送

**连接地址**: `ws://localhost:8080/api/v1/ws/diagnosis/{session_id}`

**消息类型定义**:

| 消息类型 | 描述 | 数据格式 |
|----------|------|----------|
| thinking | AI思考状态 | {type, status, message, progress} |
| token_stream | 流式Token推送 | {type, token, token_index, is_complete} |
| action_plan | 执行计划生成 | {type, analysis, next_steps} |
| execution_progress | 执行进度更新 | {type, step_id, status, progress} |
| session_update | 会话状态变更 | {type, session_id, status, metadata} |

#### 4.3.2 实时推送流程

```mermaid
sequenceDiagram
    participant Client as 前端客户端
    participant WS as WebSocket服务
    participant Agent as AgentScope智能体
    participant Queue as 消息队列
    
    Client->>WS: 建立WebSocket连接
    WS->>Client: 连接确认
    
    Client->>WS: 发送用户消息
    WS->>Agent: 调用智能体处理
    Agent->>WS: 返回thinking状态
    WS->>Client: 推送thinking事件
    
    Agent->>WS: 流式返回token
    loop 流式输出
        WS->>Client: 推送token事件
    end
    
    Agent->>WS: 生成执行计划
    WS->>Client: 推送action_plan事件
    WS->>Queue: 发送执行任务
    
    Queue->>WS: 执行进度更新
    WS->>Client: 推送execution_progress事件
```

## 5. AgentScope智能体设计

### 5.1 多智能体架构

```mermaid
graph TB
    A[用户输入] --> B[智能体调度器]
    B --> C[诊断智能体]
    B --> D[执行智能体]
    B --> E[知识智能体]
    B --> F[分析智能体]
    
    C --> G[问题分析]
    C --> H[方案生成]
    
    D --> I[命令解析]
    D --> J[结果分析]
    
    E --> K[知识检索]
    E --> L[文档推荐]
    
    F --> M[日志分析]
    F --> N[性能分析]
    
    G --> O[协作决策]
    H --> O
    I --> O
    J --> O
    K --> O
    L --> O
    M --> O
    N --> O
    
    O --> P[统一响应]
```

### 5.2 智能体职责定义

| 智能体 | 主要职责 | 输入 | 输出 |
|--------|----------|------|------|
| 诊断智能体 | 主要问题分析和诊断逻辑 | 问题描述、上下文 | 诊断分析、解决方案 |
| 执行智能体 | 命令执行和结果解析 | 执行命令、执行结果 | 执行计划、结果分析 |
| 知识智能体 | 知识检索和推荐 | 查询关键词 | 相关文档、知识点 |
| 分析智能体 | 日志分析和性能分析 | 日志数据、性能指标 | 分析报告、优化建议 |

### 5.3 智能体协作流程

```mermaid
sequenceDiagram
    participant User as 用户
    participant Scheduler as 调度器
    participant KnowledgeAgent as 知识智能体
    participant DiagnosisAgent as 诊断智能体
    participant ExecutionAgent as 执行智能体
    participant AnalysisAgent as 分析智能体
    
    User->>Scheduler: 提交问题
    Scheduler->>KnowledgeAgent: 检索相关知识
    KnowledgeAgent->>Scheduler: 返回知识文档
    
    Scheduler->>DiagnosisAgent: 问题诊断分析
    DiagnosisAgent->>Scheduler: 返回诊断结果
    
    Scheduler->>ExecutionAgent: 生成执行计划
    ExecutionAgent->>Scheduler: 返回执行步骤
    
    opt 需要分析时
        Scheduler->>AnalysisAgent: 深度分析请求
        AnalysisAgent->>Scheduler: 返回分析报告
    end
    
    Scheduler->>User: 综合响应结果
```

### 5.4 模型配置管理

**完全开源模型配置**:

| 模型名称 | 用途 | 参数规模 | 部署方式 | 成本 |
|----------|------|----------|----------|------|
| Qwen2-7B | 中文诊断分析 | 70亿参数 | Ollama本地部署 | 免费 |
| Llama3-8B | 英文执行规划 | 80亿参数 | Ollama本地部署 | 免费 |
| ChatGLM3-6B | 中文知识检索 | 60亿参数 | Ollama本地部署 | 免费 |
| CodeLlama-7B | 代码分析 | 70亿参数 | Ollama本地部署 | 免费 |

## 6. 数据处理与存储

### 6.1 关系数据库设计

**数据库选择**: PostgreSQL 15+
**连接池**: SQLAlchemy + asyncpg
**ORM框架**: SQLAlchemy 2.0 (async支持)

**核心表设计原则**:
- 使用UUID作为主键，避免ID泄露
- 添加created_at、updated_at时间戳
- 重要表添加软删除字段deleted_at
- JSON字段存储灵活的元数据信息
- 合理建立索引，优化查询性能

### 6.2 向量数据库设计

**技术选择**: Chroma (开源向量数据库)
**向量模型**: sentence-transformers/all-MiniLM-L6-v2 (免费)
**维度**: 384维向量表示

**知识库向量化流程**:
1. 文档上传和预处理
2. 文本分块（chunk_size=1000, overlap=200）
3. 向量嵌入生成
4. 存储到Chroma数据库
5. 建立文档-向量映射关系

### 6.3 缓存策略设计

**Redis缓存层级**:

| 缓存类型 | Key格式 | TTL | 用途 |
|----------|---------|-----|------|
| 会话缓存 | session:{session_id} | 1小时 | 会话状态和上下文 |
| 用户缓存 | user:{user_id} | 30分钟 | 用户信息和权限 |
| 知识缓存 | knowledge:{query_hash} | 24小时 | 知识检索结果 |
| 模型缓存 | model:{prompt_hash} | 6小时 | 大模型响应结果 |
| 限流缓存 | ratelimit:{user_id} | 1分钟 | API调用限流 |

### 6.4 搜索引擎设计

**技术选择**: Elasticsearch OSS 7.17 (开源版本)
**中文分词**: IK Analysis Plugin
**索引策略**: 按月轮转，保留6个月数据

**搜索索引结构**:

| 索引名称 | 用途 | 主要字段 |
|----------|------|----------|
| diagnosis_sessions | 会话搜索 | problem_description, solution, tags |
| knowledge_base | 知识库搜索 | title, content, category, tags |
| execution_logs | 执行日志搜索 | command, output, error_message |
| system_logs | 系统日志搜索 | level, message, component |

## 7. 消息队列与异步处理

### 7.1 Kafka主题设计

**主题分区策略**: 按session_id哈希分区，保证顺序性

| 主题名称 | 分区数 | 副本数 | 用途 |
|----------|--------|--------|------|
| diagnosis-execution-requests | 6 | 3 | 执行任务请求 |
| diagnosis-execution-results | 6 | 3 | 执行结果回调 |
| knowledge-processing-tasks | 3 | 3 | 知识库处理任务 |
| system-notifications | 3 | 3 | 系统通知消息 |
| diagnosis-status-updates | 6 | 3 | 会话状态更新 |

### 7.2 异步任务处理

**任务类型定义**:

```mermaid
graph TB
    A[异步任务] --> B[高优先级任务]
    A --> C[普通优先级任务]
    A --> D[低优先级任务]
    
    B --> E[紧急诊断]
    B --> F[实时执行]
    
    C --> G[知识检索]
    C --> H[结果分析]
    
    D --> I[文档处理]
    D --> J[日志归档]
```

**任务处理流程**:
1. 任务提交到Kafka主题
2. 消费者组轮询获取任务
3. 任务状态更新到Redis
4. 执行结果通过WebSocket推送
5. 任务完成后清理临时数据

### 7.3 消息可靠性保证

**可靠性机制**:
- Producer端：acks=all，确保所有副本确认
- Consumer端：手动提交offset，处理完成后确认
- 重试机制：指数退避重试，最大重试3次
- 死信队列：处理失败消息，人工介入处理
- 幂等性：基于message_id去重，避免重复处理

## 8. 安全设计与权限控制

### 8.1 认证授权架构

```mermaid
graph TB
    A[用户请求] --> B[API网关]
    B --> C{Token验证}
    C -->|有效| D[权限检查]
    C -->|无效| E[返回401]
    
    D --> F{权限判断}
    F -->|有权限| G[业务处理]
    F -->|无权限| H[返回403]
    
    G --> I[记录审计日志]
    I --> J[返回响应]
```

### 8.2 JWT Token设计

**Token结构**:
- Header: 加密算法（HS256）
- Payload: 用户ID、角色、权限列表、过期时间
- Signature: 密钥签名，防止篡改

**Token生命周期**:
- Access Token: 1小时有效期，用于API访问
- Refresh Token: 7天有效期，用于刷新Access Token
- 支持Token撤销，Redis黑名单机制

### 8.3 API接口安全

**安全防护措施**:

| 安全措施 | 实现方式 | 配置参数 |
|----------|----------|----------|
| 限流防护 | Redis + Token Bucket | 100req/min/user |
| SQL注入防护 | SQLAlchemy参数化查询 | 自动转义 |
| XSS防护 | 输入输出过滤 | HTML标签过滤 |
| CSRF防护 | SameSite Cookie | Strict模式 |
| 数据加密 | AES-256-GCM | 敏感字段加密 |

### 8.4 执行安全控制

**命令执行安全**:
- 白名单机制：只允许预定义的安全命令
- 参数校验：严格校验命令参数，防止注入
- 权限隔离：不同用户使用独立的执行环境
- 超时控制：命令执行超时自动终止
- 审计日志：记录所有执行命令和结果

## 9. 性能优化与可扩展性

### 9.1 数据库性能优化

**索引策略**:

| 表名 | 索引字段 | 索引类型 | 用途 |
|------|----------|----------|------|
| diagnosis_sessions | (user_id, created_at) | 复合索引 | 用户会话查询 |
| session_messages | (session_id, created_at) | 复合索引 | 会话消息排序 |
| execution_steps | (session_id, step_sequence) | 复合索引 | 步骤顺序查询 |
| knowledge_chunks | vector_embedding | 向量索引 | 相似度搜索 |

**查询优化**:
- 分页查询使用游标方式，避免深度分页性能问题
- 大表按时间分区，提高查询和维护效率
- 读写分离，读操作路由到只读副本
- 连接池优化，合理配置最大连接数

### 9.2 缓存优化策略

**多级缓存架构**:

```mermaid
graph TB
    A[用户请求] --> B[应用缓存 L1]
    B -->|Miss| C[Redis缓存 L2]
    C -->|Miss| D[数据库 L3]
    
    D --> E[数据预热]
    E --> C
    C --> F[异步更新]
    F --> B
```

**缓存策略**:
- L1缓存：应用内存缓存，存储热点数据
- L2缓存：Redis分布式缓存，支持集群
- 缓存更新：采用Cache-Aside模式
- 缓存预热：系统启动时预加载热点数据
- 缓存雪崩防护：随机TTL，避免同时过期

### 9.3 大模型服务优化

**Ollama优化配置**:
- 模型并发：支持多个模型实例同时运行
- 内存管理：合理配置模型加载和卸载策略
- GPU加速：支持NVIDIA GPU推理加速
- 量化优化：使用INT8量化减少内存占用
- 批处理：支持batch推理提高吞吐量

### 9.4 水平扩展设计

**无状态化设计**:
- 应用服务：无状态设计，支持水平扩展
- 会话状态：存储在Redis，应用重启不丢失
- 文件存储：使用对象存储，支持分布式访问
- 负载均衡：支持多实例部署，自动负载分配

## 10. 监控与运维

### 10.1 应用监控指标

**业务指标**:

| 指标名称 | 指标类型 | 统计维度 | 告警阈值 |
|----------|----------|----------|----------|
| 会话创建成功率 | 比率 | 每分钟 | <95% |
| 平均响应时间 | 延迟 | 每分钟 | >5秒 |
| 大模型调用成功率 | 比率 | 每分钟 | <98% |
| WebSocket连接数 | 计数 | 实时 | >1000 |
| 活跃用户数 | 计数 | 每分钟 | - |

**技术指标**:

| 指标名称 | 指标类型 | 统计维度 | 告警阈值 |
|----------|----------|----------|----------|
| CPU使用率 | 比率 | 每分钟 | >80% |
| 内存使用率 | 比率 | 每分钟 | >85% |
| 数据库连接数 | 计数 | 实时 | >80% |
| Redis命中率 | 比率 | 每分钟 | <90% |
| Kafka消费延迟 | 延迟 | 每分钟 | >1000ms |

### 10.2 日志管理

**结构化日志格式**:

| 字段名 | 类型 | 描述 | 示例 |
|--------|------|------|------|
| timestamp | String | 日志时间戳 | 2024-01-20T10:00:00Z |
| level | String | 日志级别 | INFO/WARN/ERROR |
| logger | String | 日志组件 | diagnosis.agent |
| message | String | 日志内容 | 会话创建成功 |
| session_id | String | 会话ID | session_123456 |
| user_id | String | 用户ID | user_789 |
| request_id | String | 请求ID | req_001 |
| duration_ms | Integer | 处理耗时 | 1500 |

**日志等级规范**:
- DEBUG: 详细调试信息，生产环境关闭
- INFO: 正常业务流程信息
- WARN: 警告信息，需要关注但不影响业务
- ERROR: 错误信息，影响业务功能
- FATAL: 严重错误，导致服务不可用

### 10.3 告警规则配置

**告警级别定义**:

| 告警级别 | 描述 | 响应时间 | 通知方式 |
|----------|------|----------|----------|
| P0-紧急 | 服务完全不可用 | 5分钟内 | 电话+短信+即时消息 |
| P1-重要 | 核心功能异常 | 15分钟内 | 短信+即时消息 |
| P2-一般 | 功能部分异常 | 1小时内 | 即时消息+邮件 |
| P3-提醒 | 性能异常或预警 | 4小时内 | 邮件 |

**告警规则示例**:
- API响应时间 > 5秒持续3分钟 → P1告警
- 数据库连接失败率 > 5% → P0告警  
- Redis内存使用率 > 90% → P2告警
- 大模型调用失败率 > 2% → P1告警

## 11. 部署与运维

### 11.1 容器化部署

**Docker镜像构建**:
- 基础镜像：python:3.11-slim
- 多阶段构建：减少镜像体积
- 安全扫描：集成镜像安全扫描
- 版本标签：支持语义化版本管理

**Docker Compose开发环境**:
- 一键启动所有依赖服务
- 开发热重载支持
- 数据持久化配置
- 网络隔离和端口映射

### 11.2 生产环境部署

**Kubernetes部署架构**:

```mermaid
graph TB
    A[LoadBalancer] --> B[Ingress Controller]
    B --> C[API Gateway]
    C --> D[Backend Pods]
    
    D --> E[PostgreSQL Cluster]
    D --> F[Redis Cluster]  
    D --> G[Kafka Cluster]
    D --> H[Ollama Service]
    
    I[Prometheus] --> J[Grafana]
    K[ElasticSearch] --> L[Kibana]
    
    D --> I
    D --> K
```

**资源配置建议**:

| 组件 | CPU请求 | CPU限制 | 内存请求 | 内存限制 | 副本数 |
|------|---------|---------|----------|----------|--------|
| API服务 | 500m | 1000m | 512Mi | 1Gi | 3 |
| Ollama服务 | 2000m | 4000m | 4Gi | 8Gi | 2 |
| PostgreSQL | 1000m | 2000m | 2Gi | 4Gi | 1 |
| Redis | 500m | 1000m | 1Gi | 2Gi | 3 |
| Kafka | 1000m | 2000m | 2Gi | 4Gi | 3 |

### 11.3 CI/CD流水线

**流水线阶段**:

```mermaid
graph LR
    A[代码提交] --> B[单元测试]
    B --> C[代码质量检查]
    C --> D[安全扫描]
    D --> E[构建镜像]
    E --> F[集成测试]
    F --> G[部署测试环境]
    G --> H[自动化测试]
    H --> I[部署生产环境]
```

**质量门禁**:
- 单元测试覆盖率 > 80%
- 代码质量评分 > B级
- 安全漏洞数量 = 0
- 性能测试通过率 = 100%

## 12. 前端Demo设计

### 12.1 Demo功能需求

为了便于测试后端接口，需要开发一个简单的前端Demo，包含以下核心功能：

**主要功能模块**:
- 用户登录/注销
- 创建诊断会话
- 流式对话界面（支持SSE）
- 执行结果反馈
- 会话历史查看
- 知识库文档上传

### 12.2 技术栈选择

**前端框架**: React 18 + TypeScript
**UI组件库**: Ant Design 5.x
**状态管理**: Redux Toolkit + RTK Query
**HTTP客户端**: Axios
**实时通信**: EventSource (SSE) + WebSocket
**构建工具**: Vite

### 12.3 页面结构设计

```mermaid
graph TB
    A[登录页] --> B[主界面]
    B --> C[对话区域]
    B --> D[会话列表]
    B --> E[功能操作区]
    
    C --> F[消息列表]
    C --> G[输入框]
    C --> H[执行操作面板]
    
    D --> I[历史会话]
    D --> J[会话搜索]
    
    E --> K[知识库管理]
    E --> L[系统设置]
```

### 12.4 核心组件设计

| 组件名称 | 功能描述 | Props接口 |
|----------|----------|-----------|
| LoginForm | 用户登录表单 | onLogin, loading |
| ChatInterface | 对话界面主组件 | sessionId, messages |
| MessageList | 消息列表展示 | messages, onExecute |
| StreamingMessage | 流式消息组件 | content, isStreaming |
| ExecutionPanel | 执行操作面板 | stepInfo, onSubmit |
| SessionList | 会话列表 | sessions, onSelect |
| KnowledgeUpload | 知识库上传 | onUpload, fileTypes |

### 12.5 状态管理设计

**Redux Store结构**:

```typescript
interface RootState {
  auth: {
    user: User | null;
    token: string | null;
    isAuthenticated: boolean;
  };
  diagnosis: {
    currentSession: DiagnosisSession | null;
    sessions: DiagnosisSession[];
    messages: Message[];
    isStreaming: boolean;
  };
  knowledge: {
    documents: Document[];
    uploadProgress: number;
  };
  ui: {
    loading: boolean;
    error: string | null;
  };
}
```

### 12.6 API集成设计

**RTK Query API定义**:

```typescript
export const diagnosisApi = createApi({
  reducerPath: 'diagnosisApi',
  baseQuery: fetchBaseQuery({
    baseUrl: '/api/v1/',
    prepareHeaders: (headers, { getState }) => {
      const token = (getState() as RootState).auth.token;
      if (token) {
        headers.set('authorization', `Bearer ${token}`);
      }
      return headers;
    },
  }),
  tagTypes: ['Session', 'Message', 'Document'],
  endpoints: (builder) => ({
    createSession: builder.mutation({...}),
    streamChat: builder.mutation({...}),
    submitFeedback: builder.mutation({...}),
    getSessions: builder.query({...}),
    uploadDocument: builder.mutation({...}),
  }),
});
```

### 12.7 实时通信实现

**SSE流式接收**:

```typescript
class StreamingService {
  private eventSource: EventSource | null = null;
  
  public startStreaming(sessionId: string, message: string) {
    const url = `/api/v1/diagnosis/sessions/${sessionId}/stream`;
    this.eventSource = new EventSource(url);
    
    this.eventSource.addEventListener('thinking', (event) => {
      // 处理AI思考状态
    });
    
    this.eventSource.addEventListener('token', (event) => {
      // 处理流式token
    });
    
    this.eventSource.addEventListener('action_plan', (event) => {
      // 处理执行计划
    });
  }
  
  public stopStreaming() {
    if (this.eventSource) {
      this.eventSource.close();
      this.eventSource = null;
    }
  }
}
```

### 12.8 界面交互设计

**对话界面布局**:
- 左侧：会话列表（20%宽度）
- 中间：对话区域（60%宽度）
- 右侧：操作面板（20%宽度）

**消息类型样式**:
- 用户消息：右对齐，蓝色气泡
- AI消息：左对齐，灰色气泡，支持流式显示
- 系统消息：居中，特殊样式
- 执行结果：代码块样式，语法高亮

**实时状态指示**:
- AI思考中：显示动态loading动画
- 流式输出：逐字显示效果
- 执行中：进度条显示
- 连接状态：WebSocket连接状态指示器