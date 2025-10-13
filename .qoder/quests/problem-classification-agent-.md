# 问题分类智能体设计文档

## 概述

### 设计目标
为现有智能诊断系统增加问题分类智能体，实现用户问题的智能意图识别和知识库路由功能。该智能体作为系统的入口智能体，负责分析用户输入的问题描述，自动识别问题类型，并将请求路由到合适的知识库分类进行后续诊断。

### 核心价值
- **智能路由**: 根据问题类型自动选择最合适的知识库分类
- **意图识别**: 深度理解用户问题的真实意图和上下文
- **分类标准化**: 建立统一的问题分类体系和决策规则
- **系统整合**: 无缝集成到现有多智能体协作架构中

### 解决的问题
1. 当前系统缺乏统一的问题入口分类机制
2. 现有问题分类文档未被智能体系统利用
3. 知识库分类体系需要扩展以支持问题分类
4. 存储架构混乱，需要统一迁移到Elasticsearch

## 技术架构

### 整体架构设计

```mermaid
graph TD
    User[用户输入问题] --> ClassificationAgent[问题分类智能体]
    ClassificationAgent --> IntentAnalysis[意图分析模块]
    ClassificationAgent --> CategoryMapping[分类映射模块]
    ClassificationAgent --> KnowledgeRouter[知识库路由模块]
    
    IntentAnalysis --> ProblemTypeClassification[问题类型分类规则]
    CategoryMapping --> CategoryService[分类服务]
    KnowledgeRouter --> ESStorage[Elasticsearch存储]
    
    ClassificationAgent --> Coordinator[协调器]
    Coordinator --> DiagnosisAgent[诊断智能体]
    Coordinator --> KnowledgeAgent[知识智能体]
    Coordinator --> ExecutionAgent[执行智能体]
    Coordinator --> AnalysisAgent[分析智能体]
    
    ESStorage --> DiagnosisKB[诊断知识库]
    ESStorage --> ExecutionKB[执行知识库]
    ESStorage --> KnowledgeKB[知识管理库]
    ESStorage --> AnalysisKB[分析知识库]
    ESStorage --> ClassificationKB[分类知识库]
```

### 核心组件设计

#### 问题分类智能体
作为新增的第五个核心智能体，负责问题的初步分析和分类路由：

- **智能体类型**: `CLASSIFICATION_AGENT`
- **主要职责**: 问题意图识别、类型分类、知识库路由
- **协作关系**: 与协调器直接交互，为其他智能体提供分类结果

#### 意图分析模块
基于现有的问题类型分类规则，实现智能化的意图识别：

```mermaid
classDiagram
    class IntentAnalysisModule {
        +analyze_intent(problem_description: str) IntentResult
        +extract_parameters(problem_description: str, intent_type: str) Dict
        +calculate_confidence(analysis_result: Dict) float
        +validate_classification(intent_result: IntentResult) bool
    }
    
    class IntentResult {
        +diagnosis_type: str
        +parameters: Dict
        +confidence: float
        +reasoning: str
        +knowledge_category: str
    }
    
    class ProblemTypeClassifier {
        +classify_website_access(description: str) ClassificationResult
        +classify_network_connectivity(description: str) ClassificationResult
        +classify_service_health(description: str) ClassificationResult
        +classify_general_diagnosis(description: str) ClassificationResult
    }
    
    IntentAnalysisModule --> IntentResult : "生成"
    IntentAnalysisModule --> ProblemTypeClassifier : "使用"
```

## 知识库分类扩展

### 新增分类类型
在现有四种知识库分类基础上，新增第五种分类：

| 分类类型 | 英文标识 | 中文名称 | 适用智能体 | 用途描述 |
|---------|---------|---------|-----------|----------|
| DIAGNOSIS_KNOWLEDGE | 诊断知识库 | 诊断智能体 | 故障分析和问题排查 |
| EXECUTION_KNOWLEDGE | 执行知识库 | 执行智能体 | API调用和操作执行 |
| KNOWLEDGE_MANAGEMENT | 知识管理库 | 知识智能体 | 上下文管理和知识检索 |
| ANALYSIS_KNOWLEDGE | 分析知识库 | 分析智能体 | 数据分析和性能监控 |
| **CLASSIFICATION_KNOWLEDGE** | **分类知识库** | **分类智能体** | **问题分类和意图识别** |

### 分类映射关系

```mermaid
graph LR
    ClassificationAgent[分类智能体] --> ClassificationKB[分类知识库]
    ClassificationKB --> ProblemTypes[问题类型规则]
    ClassificationKB --> IntentPatterns[意图识别模式]
    ClassificationKB --> RoutingRules[路由决策规则]
    ClassificationKB --> DomainMappings[领域映射表]
    
    ClassificationResult[分类结果] --> DiagnosisKB[诊断知识库]
    ClassificationResult --> ExecutionKB[执行知识库]
    ClassificationResult --> KnowledgeKB[知识管理库]
    ClassificationResult --> AnalysisKB[分析知识库]
```

## 数据流设计

### 问题分类流程

```mermaid
sequenceDiagram
    participant User as 用户
    participant Coordinator as 协调器
    participant ClassificationAgent as 分类智能体
    participant IntentAnalysis as 意图分析
    participant CategoryService as 分类服务
    participant ESStorage as ES存储
    participant DiagnosisAgent as 诊断智能体
    
    User->>Coordinator: 提交问题描述
    Coordinator->>ClassificationAgent: 请求问题分类
    ClassificationAgent->>IntentAnalysis: 分析问题意图
    IntentAnalysis->>CategoryService: 查询分类规则
    CategoryService->>ESStorage: 检索分类知识
    ESStorage-->>CategoryService: 返回分类规则
    CategoryService-->>IntentAnalysis: 返回匹配结果
    IntentAnalysis-->>ClassificationAgent: 返回意图分析结果
    ClassificationAgent->>CategoryService: 确定目标知识库
    CategoryService-->>ClassificationAgent: 返回路由信息
    ClassificationAgent-->>Coordinator: 返回分类结果
    Coordinator->>DiagnosisAgent: 路由到目标智能体
    DiagnosisAgent-->>User: 执行具体诊断
```

### 分类决策逻辑

```mermaid
flowchart TD
    Start[用户问题输入] --> Extract[提取关键特征]
    Extract --> DomainCheck{包含域名/URL?}
    DomainCheck -->|是| WebsiteAccess[网站访问故障]
    DomainCheck -->|否| IPCheck{包含IP地址?}
    IPCheck -->|是| NetworkConn[网络连通性诊断]
    IPCheck -->|否| ServiceCheck{包含服务/端口?}
    ServiceCheck -->|是| ServiceHealth[服务健康检查]
    ServiceCheck -->|否| GeneralDiag[通用诊断]
    
    WebsiteAccess --> DiagnosisKB[诊断知识库]
    NetworkConn --> DiagnosisKB
    ServiceHealth --> DiagnosisKB
    GeneralDiag --> ClassificationKB[分类知识库]
    
    DiagnosisKB --> TargetAgent[目标智能体]
    ClassificationKB --> FurtherAnalysis[进一步分析]
```

## Elasticsearch存储迁移

### 存储架构统一

当前系统存在多种存储方式的问题，需要将所有存储功能统一迁移到Elasticsearch 8.17：

#### 迁移范围
- **SQLite数据库**: `knowledge_base.db` 及相关文件
- **Chroma向量数据库**: 向量嵌入数据
- **文件系统存储**: 知识库文档文件
- **Redis缓存**: 部分缓存数据需要重新设计

#### ES索引设计

```mermaid
graph TD
    ES[Elasticsearch 8.17] --> KnowledgeIndex[knowledge_entries]
    ES --> CategoryIndex[knowledge_categories] 
    ES --> AgentIndex[agent_mappings]
    ES --> SessionIndex[session_data]
    ES --> ExecutionIndex[execution_logs]
    ES --> ClassificationIndex[classification_rules]
    
    KnowledgeIndex --> TextFields[文本字段]
    KnowledgeIndex --> VectorFields[向量字段]
    KnowledgeIndex --> MetadataFields[元数据字段]
    
    TextFields --> Title[title]
    TextFields --> Content[content]
    TextFields --> Keywords[keywords]
    
    VectorFields --> ContentVector[content_vector]
    VectorFields --> TitleVector[title_vector]
    
    MetadataFields --> Category[category]
    MetadataFields --> Tags[tags]
    MetadataFields --> Quality[quality_score]
```

### 索引映射定义

#### 知识条目索引
```json
{
  "mappings": {
    "properties": {
      "title": {"type": "text", "analyzer": "ik_max_word"},
      "content": {"type": "text", "analyzer": "ik_max_word"},
      "content_vector": {"type": "dense_vector", "dims": 768},
      "category": {"type": "keyword"},
      "tags": {"type": "keyword"},
      "diagnosis_type": {"type": "keyword"},
      "parameters": {"type": "object"},
      "quality_score": {"type": "float"},
      "agent_type": {"type": "keyword"},
      "created_at": {"type": "date"},
      "updated_at": {"type": "date"}
    }
  }
}
```

#### 分类规则索引
```json
{
  "mappings": {
    "properties": {
      "rule_name": {"type": "keyword"},
      "pattern": {"type": "text", "analyzer": "ik_max_word"},
      "diagnosis_type": {"type": "keyword"},
      "priority": {"type": "integer"},
      "parameters_template": {"type": "object"},
      "confidence_threshold": {"type": "float"},
      "examples": {"type": "text"},
      "is_active": {"type": "boolean"}
    }
  }
}
```

## 智能体集成

### 分类智能体实现

#### 智能体注册
```mermaid
classDiagram
    class ClassificationAgent {
        +agent_id: str = "classification_agent"
        +agent_type: str = "CLASSIFICATION"
        +name: str = "问题分类智能体"
        +description: str = "负责问题意图识别和知识库路由"
        +analyze_problem(problem_description: str) ClassificationResult
        +route_to_knowledge_base(classification_result: ClassificationResult) RoutingInfo
        +extract_parameters(problem_description: str, problem_type: str) Dict
        +validate_routing(routing_info: RoutingInfo) bool
    }
    
    class ClassificationResult {
        +diagnosis_type: str
        +target_category: str
        +parameters: Dict
        +confidence: float
        +reasoning: str
        +suggested_agent: str
    }
    
    class RoutingInfo {
        +target_agent: str
        +knowledge_category: str
        +search_parameters: Dict
        +routing_priority: int
    }
    
    ClassificationAgent --> ClassificationResult : "生成"
    ClassificationAgent --> RoutingInfo : "生成"
```

### 协调器集成

修改现有协调器以支持分类智能体：

```mermaid
sequenceDiagram
    participant User as 用户
    participant Coordinator as 协调器
    participant ClassificationAgent as 分类智能体
    participant TargetAgent as 目标智能体
    
    User->>Coordinator: 发送诊断请求
    Coordinator->>Coordinator: 初始化智能体(包括分类智能体)
    Coordinator->>ClassificationAgent: 第一步：问题分类
    ClassificationAgent-->>Coordinator: 返回分类结果
    Coordinator->>Coordinator: 根据分类结果选择目标智能体
    Coordinator->>TargetAgent: 路由到目标智能体
    TargetAgent-->>Coordinator: 返回处理结果
    Coordinator-->>User: 返回最终响应
```

## API接口设计

### 分类服务API

#### 问题分类接口
**HTTP方法**: POST  
**URL路径**: `/api/v1/classification/analyze`  
**请求体**:
```json
{
  "problem_description": "用户问题描述",
  "context": {
    "session_id": "会话ID",
    "user_id": "用户ID",
    "previous_classifications": []
  }
}
```

**响应体**:
```json
{
  "classification_result": {
    "diagnosis_type": "website_access",
    "parameters": {
      "domain": "www.example.com"
    },
    "confidence": 0.95,
    "reasoning": "问题描述包含明确的域名和访问问题",
    "target_category": "DIAGNOSIS_KNOWLEDGE",
    "suggested_agent": "diagnosis_agent"
  },
  "routing_info": {
    "target_agent": "diagnosis_agent",
    "knowledge_category": "DIAGNOSIS_KNOWLEDGE",
    "search_parameters": {
      "domain": "www.example.com",
      "diagnosis_type": "website_access"
    }
  }
}
```

#### 分类规则管理接口
**HTTP方法**: POST  
**URL路径**: `/api/v1/classification/rules`  
**功能**: 创建新的分类规则

**HTTP方法**: GET  
**URL路径**: `/api/v1/classification/rules`  
**功能**: 获取所有分类规则

**HTTP方法**: PUT  
**URL路径**: `/api/v1/classification/rules/{rule_id}`  
**功能**: 更新分类规则

## 数据迁移方案

### SQLite到Elasticsearch迁移

#### 迁移步骤
1. **数据分析阶段**
   - 分析现有SQLite数据库结构
   - 识别数据类型和关系
   - 制定字段映射方案

2. **索引创建阶段**
   - 在ES中创建对应索引
   - 配置中文分词器
   - 设置向量字段映射

3. **数据转换阶段**
   - 提取SQLite中的知识条目
   - 转换为ES文档格式
   - 生成向量嵌入

4. **批量导入阶段**
   - 使用ES Bulk API批量导入
   - 设置合适的批次大小
   - 监控导入进度和错误

#### 迁移脚本结构
```mermaid
flowchart TD
    SQLiteDB[(SQLite Database)] --> DataExtractor[数据提取器]
    DataExtractor --> DataTransformer[数据转换器]
    DataTransformer --> VectorGenerator[向量生成器]
    VectorGenerator --> ESBulkLoader[ES批量加载器]
    ESBulkLoader --> ESCluster[(Elasticsearch)]
    
    DataExtractor --> ValidationChecker[数据验证器]
    ValidationChecker --> MigrationReport[迁移报告]
```

### Chroma向量数据迁移

#### 向量数据处理
1. **向量提取**: 从Chroma数据库导出向量数据
2. **格式转换**: 转换为ES dense_vector格式
3. **元数据映射**: 保持向量与原始文档的关联
4. **批量索引**: 使用ES的向量索引功能

## 测试策略

### 分类准确性测试

#### 测试用例设计
基于现有的问题类型分类规则，设计完整的测试用例集：

| 测试类别 | 测试用例数量 | 预期准确率 |
|---------|-------------|-----------|
| 网站访问故障 | 20个 | >95% |
| 网络连通性 | 15个 | >90% |
| 服务健康检查 | 15个 | >90% |
| 通用诊断 | 10个 | >80% |

#### 性能测试指标
- **分类响应时间**: <500ms
- **ES查询性能**: <200ms
- **向量检索性能**: <300ms
- **并发处理能力**: 100 QPS

### 集成测试场景

```mermaid
graph TD
    User[用户输入] --> ClassificationTest[分类测试]
    ClassificationTest --> RoutingTest[路由测试]
    RoutingTest --> KnowledgeTest[知识库测试]
    KnowledgeTest --> DiagnosisTest[诊断测试]
    DiagnosisTest --> ResponseTest[响应测试]
    
    ClassificationTest --> AccuracyCheck[准确性检查]
    RoutingTest --> PerformanceCheck[性能检查]
    KnowledgeTest --> DataIntegrityCheck[数据完整性检查]
```

## 部署架构

### 系统组件部署

```mermaid
graph TD
    LB[负载均衡器] --> API[API网关]
    API --> ClassificationService[分类服务]
    API --> DiagnosisService[诊断服务]
    API --> KnowledgeService[知识服务]
    
    ClassificationService --> ESCluster[Elasticsearch集群]
    DiagnosisService --> ESCluster
    KnowledgeService --> ESCluster
    
    ESCluster --> MasterNode[Master节点]
    ESCluster --> DataNode1[数据节点1]
    ESCluster --> DataNode2[数据节点2]
    ESCluster --> DataNode3[数据节点3]
    
    ClassificationService --> RedisCluster[Redis集群]
    ClassificationService --> MessageQueue[消息队列]
```

### 配置管理

#### ES集群配置
- **节点配置**: 3个数据节点，1个主节点
- **索引分片**: 每个索引5个主分片，1个副本
- **内存设置**: 堆内存设置为物理内存的50%
- **中文分词**: 配置IK分词器

#### 服务配置
- **分类服务**: 独立部署，支持水平扩展
- **缓存策略**: Redis缓存分类结果，TTL 1小时
- **监控告警**: 集成Prometheus监控

## 监控与运维

### 监控指标

#### 业务指标
- 问题分类准确率
- 分类响应时间分布
- 知识库命中率
- 用户满意度评分

#### 技术指标
- ES集群健康状态
- 索引查询性能
- 向量检索延迟
- 系统资源使用率

### 运维操作

#### 日常维护
- 定期清理过期缓存
- 监控ES集群状态
- 备份重要索引数据
- 更新分类规则

#### 故障处理
```mermaid
flowchart TD
    Alert[监控告警] --> Diagnosis[故障诊断]
    Diagnosis --> ESIssue{ES集群问题?}
    Diagnosis --> ClassificationIssue{分类服务问题?}
    Diagnosis --> DataIssue{数据问题?}
    
    ESIssue --> RestartES[重启ES服务]
    ESIssue --> CheckIndices[检查索引状态]
    ClassificationIssue --> RestartService[重启分类服务]
    ClassificationIssue --> CheckCache[检查缓存状态]
    DataIssue --> ValidateData[验证数据完整性]
    DataIssue --> ReindexData[重建索引]
```