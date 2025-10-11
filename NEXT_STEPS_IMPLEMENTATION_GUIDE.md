# 智能诊断系统优化 - 后续实施指南

## 当前状态

### ✅ 已完成 (约30%进度)

**阶段1部分完成**:
- ✅ 系统架构分析
- ✅ 数据库结构确认

**阶段2完全完成**:
- ✅ 7个核心知识库文档创建 (3,201行)
- ✅ 覆盖API解析、诊断流程、参数映射、上下文管理、错误处理5大领域

### 📋 待完成任务清单

## 阶段1: 后端服务合并 (剩余4个任务)

### 任务1.3: 迁移用户认证系统到8003端口

**目标**: 将main_server.py的认证功能整合到backend/app

**实施步骤**:
1. 分析main_server.py的登录和JWT验证逻辑
2. 确认backend/app/api/v1/auth.py是否已有完整实现
3. 如需要,将main_server.py的认证逻辑迁移
4. 确保JWT令牌格式兼容
5. 测试登录和令牌验证功能

**关键文件**:
- `/data/workspace/AIOperation/main_server.py` (源)
- `/data/workspace/AIOperation/backend/app/api/v1/auth.py` (目标)
- `/data/workspace/AIOperation/backend/app/core/security.py`

### 任务1.4: 迁移会话管理功能

**目标**: 将诊断会话管理整合到统一服务

**实施步骤**:
1. 分析main_server.py的会话创建和管理逻辑
2. 确认backend已有DiagnosisSession和SessionMessage模型
3. 迁移会话API路由到backend/app/api/v1/diagnosis.py
4. 迁移流式诊断接口
5. 确保上下文持久化到数据库

**关键文件**:
- `/data/workspace/AIOperation/main_server.py` (源)
- `/data/workspace/AIOperation/backend/app/api/v1/diagnosis.py` (目标)
- `/data/workspace/AIOperation/backend/app/models/database/diagnosis.py`

### 任务1.5: 整合API路由

**目标**: 统一所有API到8003端口

**实施步骤**:
1. 列出main_server.py的所有API端点
2. 在backend/app/api/v1/中创建或更新对应路由
3. 确保所有端点在8003端口可用
4. 更新API版本管理
5. 添加必要的中间件(认证、日志等)

**需要整合的端点**:
- POST /api/v1/auth/login
- GET /api/v1/auth/me
- POST /api/v1/diagnosis/sessions
- GET /api/v1/diagnosis/sessions
- GET /api/v1/diagnosis/sessions/{id}
- POST /api/v1/diagnosis/sessions/{id}/stream

### 任务1.6: 测试合并后的服务

**测试清单**:
- [ ] 用户登录功能
- [ ] JWT令牌验证
- [ ] 会话创建和查询
- [ ] 流式诊断对话
- [ ] Ollama集成
- [ ] 知识库检索
- [ ] 数据库持久化
- [ ] API文档生成

## 阶段2补充: 知识库上传 (1个任务)

### 任务2.6: 上传知识库文档到向量数据库

**目标**: 将7个知识库文档向量化并上传

**实施步骤**:
1. 确认向量数据库服务运行(ChromaDB或类似)
2. 使用enhanced_api_server_v2.py的上传功能
3. 或通过API上传每个文档:
   ```bash
   curl -X POST http://localhost:8003/api/v1/knowledge/documents/upload \
     -F "file=@knowledge_base/parsing/api_parsing_dns.md" \
     -F "title=DNS解析结果解析指导" \
     -F "category=api_parsing"
   ```
4. 验证文档已成功向量化
5. 测试语义搜索功能

**需要上传的文档**:
- knowledge_base/parsing/api_parsing_dns.md
- knowledge_base/parsing/api_parsing_ping.md
- knowledge_base/parsing/api_parsing_http.md
- knowledge_base/flows/diagnosis_flow_website.md
- knowledge_base/mappings/parameter_mapping_network.md
- knowledge_base/context/context_management_network.md
- knowledge_base/errors/error_handling_network.md

## 阶段3: 系统架构调整 (4个任务)

### 任务3.1: 移除硬编码判断逻辑

**目标**: 清理代码中的业务判断逻辑

**实施步骤**:
1. 使用grep搜索业务相关的if-else判断:
   ```bash
   grep -r "if.*status.*==" backend/app/services/
   grep -r "elif.*error" backend/app/services/
   ```
2. 识别硬编码的决策逻辑
3. 将这些逻辑替换为Ollama调用
4. 示例重构:
   ```python
   # 重构前 (硬编码)
   if dns_result['status'] == 'success':
       next_step = 'ping_test'
   else:
       next_step = 'check_dns_server'
   
   # 重构后 (知识库驱动)
   next_step = await ollama_decision_engine.decide_next_step(
       current_step='dns_resolve',
       result=dns_result,
       knowledge_base_query='DNS解析结果解析'
   )
   ```

### 任务3.2: 实现Ollama驱动的智能解析系统

**目标**: 开发知识库驱动的结果解析引擎

**核心组件设计**:

```python
# backend/app/services/llm/knowledge_driven_parser.py

class KnowledgeDrivenParser:
    """基于知识库的智能解析器"""
    
    async def parse_api_result(
        self, 
        api_name: str,
        result: dict,
        context: dict
    ) -> dict:
        """
        解析API结果
        1. 从知识库检索解析规则
        2. 使用Ollama分析结果
        3. 返回结构化的解析结果
        """
        # 检索相关知识
        knowledge = await self.search_knowledge(
            query=f"API解析规则 {api_name}"
        )
        
        # 构造Ollama提示词
        prompt = self._build_parse_prompt(
            api_name=api_name,
            result=result,
            knowledge=knowledge,
            context=context
        )
        
        # 调用Ollama
        parsed = await self.ollama_client.generate(
            prompt=prompt,
            model="qwen2:7b"
        )
        
        return self._extract_structured_result(parsed)
```

**实施步骤**:
1. 创建KnowledgeDrivenParser类
2. 实现知识库检索方法
3. 实现Ollama调用封装
4. 实现结果结构化提取
5. 编写单元测试

### 任务3.3: 重构上下文管理系统

**目标**: 实现完全基于知识库的上下文管理

**核心组件设计**:

```python
# backend/app/services/diagnosis/context_manager.py

class KnowledgeBasedContextManager:
    """基于知识库的上下文管理器"""
    
    async def extract_key_info(
        self,
        step_result: dict,
        step_name: str
    ) -> dict:
        """根据知识库指导提取关键信息"""
        # 检索上下文管理规则
        rules = await self.search_knowledge(
            query=f"上下文管理 {step_name} 关键信息提取"
        )
        
        # 使用Ollama提取
        key_info = await self.ollama_extract(
            result=step_result,
            rules=rules
        )
        
        return key_info
    
    async def compress_context(
        self,
        context: dict,
        size_limit: int = 10240
    ) -> dict:
        """智能压缩上下文"""
        if self._get_size(context) <= size_limit:
            return context
        
        # 检索压缩策略
        strategy = await self.search_knowledge(
            query="上下文压缩策略"
        )
        
        # 使用Ollama压缩
        compressed = await self.ollama_compress(
            context=context,
            strategy=strategy,
            target_size=size_limit
        )
        
        return compressed
```

### 任务3.4: 实现动态决策树系统

**目标**: 开发基于诊断结果的动态分支决策

**核心组件设计**:

```python
# backend/app/services/diagnosis/decision_tree.py

class DynamicDecisionTree:
    """动态决策树引擎"""
    
    async def decide_next_step(
        self,
        current_step: str,
        step_result: dict,
        context: dict
    ) -> dict:
        """
        决定下一步操作
        完全基于知识库的诊断流程
        """
        # 检索诊断流程规则
        flow_rules = await self.search_knowledge(
            query=f"诊断流程 {current_step} 决策分支"
        )
        
        # 使用Ollama进行决策
        decision = await self.ollama_decide(
            current_step=current_step,
            result=step_result,
            context=context,
            flow_rules=flow_rules
        )
        
        return {
            'next_action': decision['action'],
            'parameters': decision['parameters'],
            'reason': decision['reason']
        }
```

## 阶段4: 网管API接口简化 (3个任务)

### 任务4.1: 简化DNS解析接口

**当前接口** (mock_services):
```python
@app.post("/dns/resolve")
async def dns_resolve(request: DNSResolveRequest):
    # 包含多个可选参数
    pass
```

**简化后**:
```python
class SimpleDNSRequest(BaseModel):
    domain: str  # 只保留必需参数

@app.post("/dns/resolve")
async def dns_resolve(request: SimpleDNSRequest):
    # 返回精简字段
    return {
        "status": "success",
        "primary_ip": "...",
        "resolved_ips": [...],
        "response_time": 23
    }
```

### 任务4.2: 简化Ping测试接口

**简化方案**:
- 移除参数: source, count, timeout, packet_size
- 只保留: target
- 返回字段精简为: connectivity_status, packet_loss_rate, avg_rtt

### 任务4.3: 更新API文档

更新以下文档:
- mock_services/README.md
- docs/api_specification.md
- 在线API文档(Swagger/OpenAPI)

## 阶段5: 系统测试与验证 (3个任务)

### 任务5.1: 测试Ollama的知识库检索和决策能力

**测试用例**:
1. 测试DNS解析结果的智能解析
2. 测试决策分支的准确性
3. 测试参数映射的正确性
4. 测试上下文压缩功能
5. 测试错误处理和恢复

### 任务5.2: 端到端集成测试

**测试场景**:
1. 网站访问故障完整诊断流程
2. 包含分支跳转的复杂场景
3. 错误恢复场景
4. 高并发场景

### 任务5.3: 验证零硬编码保证

**验证方法**:
1. 静态代码分析 - 搜索业务判断逻辑
2. 动态测试 - 断开知识库连接,验证系统无法决策
3. 知识库更新测试 - 修改规则,验证行为改变

## 快速启动指南

### 立即可执行的任务

1. **上传知识库文档** (最简单,可立即执行)
   ```bash
   cd /data/workspace/AIOperation
   # 确保8003端口服务运行
   python enhanced_api_server_v2.py &
   
   # 上传文档
   for file in knowledge_base/parsing/*.md; do
     curl -X POST http://localhost:8003/api/v1/knowledge/documents/upload \
       -F "file=@$file" \
       -F "title=$(basename $file)" \
       -F "category=parsing"
   done
   ```

2. **开始服务合并工作** (需要代码编写)
   - 复制main_server.py的认证逻辑到backend/app
   - 测试认证功能是否正常

3. **实现智能解析器原型** (核心功能)
   - 创建KnowledgeDrivenParser类
   - 实现基本的知识库检索和Ollama调用

## 预计工作量

| 阶段 | 剩余任务 | 预计工时 | 难度 |
|------|---------|---------|------|
| 阶段1 (服务合并) | 4个 | 16-24小时 | 中等 |
| 阶段2 (知识库上传) | 1个 | 2-4小时 | 简单 |
| 阶段3 (架构调整) | 4个 | 32-48小时 | 困难 |
| 阶段4 (API简化) | 3个 | 8-12小时 | 简单 |
| 阶段5 (测试验证) | 3个 | 16-24小时 | 中等 |
| **总计** | **15个** | **74-112小时** | **3-4周** |

## 风险提示

1. **Ollama性能**: 大规模使用可能影响响应速度,需要优化
2. **知识库检索准确性**: 需要调优向量化和检索算法
3. **向后兼容**: 服务合并时需要保持API兼容性
4. **测试覆盖**: 需要充分的测试确保质量

## 建议的实施顺序

**第1周**: 
- 完成知识库文档上传
- 完成服务合并(阶段1)

**第2周**:
- 实现KnowledgeDrivenParser
- 实现KnowledgeBasedContextManager

**第3周**:
- 实现DynamicDecisionTree
- 移除硬编码逻辑

**第4周**:
- API简化
- 全面测试和验证

---

**文档创建时间**: 2025-10-11  
**当前完成进度**: 30%  
**预计总耗时**: 3-4周  
**优先级**: 知识库上传 > 服务合并 > 智能解析器实现
