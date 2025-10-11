# 硬编码逻辑清理报告

## 目标

移除系统中的硬编码业务判断逻辑,实现完全知识库驱动的架构。

## 扫描结果

### 需要保留的条件判断(框架逻辑)

以下文件包含的条件判断是框架级别的控制逻辑,**不需要清理**:

1. **`backend/app/api/v1/diagnosis.py`**
   - L108, L322, L456, L485, L487: 错误处理和流控制逻辑
   - L394: 消息类型判断(数据处理逻辑)
   - L451: chunk类型判断(流式响应处理)
   - **结论**: ✅ 这些都是框架逻辑,不属于业务决策

2. **`backend/app/services/execution/http_client.py`**
   - L216: `_should_retry` - HTTP重试逻辑
   - L294, L109: URL格式验证(`startswith('http://', 'https://')`)
   - L440: 单例模式判断
   - **结论**: ✅ 这些是HTTP客户端的技术逻辑

3. **`backend/app/services/execution/response_processor.py`**
   - L567-571: HTTP状态码分类(`is_success`, `is_client_error`, `is_server_error`)
   - L578: 响应数据存在性检查
   - L658, L661: 性能指标判断(重试次数、响应时间)
   - **结论**: ✅ 这些是响应处理的技术逻辑

4. **`backend/app/services/execution/parameter_generator.py`**
   - L182, L275, L279, L283, L287: 参数生成的多种策略尝试
   - **结论**: ⚠️ 需要审查,可能需要重构为知识库驱动

### 需要清理的硬编码业务逻辑 ⚠️

#### 1. `interface_knowledge_service.py` (L303) - **高优先级**

**问题代码**:
```python
if any(word in problem_lower for word in ["连接", "连通", "ping", "无法访问", "超时"]):
    # 硬编码的问题类型判断
```

**问题**: 
- 使用硬编码关键词判断问题类型
- 违反了"零硬编码"原则

**解决方案**:
使用Ollama基于知识库理解问题描述,动态确定问题类型。

**重构方案**:
```python
async def analyze_problem_type(self, problem_description: str) -> str:
    """
    使用Ollama理解问题类型
    
    完全基于知识库的问题分类,无硬编码关键词
    """
    # 从知识库检索问题类型分类规则
    classification_knowledge = await self.kb_client.search(
        query="问题类型分类规则 诊断场景",
        collection_name="diagnosis_flows",
        top_k=2
    )
    
    # 使用Ollama分析
    prompt = f"""
基于以下知识库规则,分析问题描述的类型。

知识库规则:
{classification_knowledge}

问题描述:
{problem_description}

请输出问题类型,如: website_access, network_connectivity, service_health
"""
    
    response = await self.ollama_client.generate(
        model="qwen2:7b",
        prompt=prompt,
        temperature=0.1
    )
    
    return response.get("response", "").strip()
```

**预计工作量**: 2小时

#### 2. `parameter_generator.py` (L182-287) - **中优先级**

**问题代码**:
```python
if param_name not in self.mapping_rules:
    # 硬编码的参数映射逻辑
elif self._try_context_mapping(...):
elif self._try_previous_results(...):
elif self._try_default_value(...):
elif self._try_intelligent_inference(...):
```

**问题**:
- 参数映射策略硬编码在代码中
- 策略优先级固定

**解决方案**:
已有的`KnowledgeBasedContextManager.map_parameters()`方法提供了知识库驱动的参数映射。

**重构方案**:
- 替换旧的`parameter_generator.py`为新的`context_manager.py`
- 所有参数映射通过知识库规则驱动

**预计工作量**: 1小时(主要是替换调用)

### 已经实现知识库驱动的组件 ✅

以下新组件已经实现了零硬编码架构:

1. ✅ **`KnowledgeDrivenParser`** (329行)
   - 所有解析规则来自知识库
   - 使用Ollama动态解析API结果

2. ✅ **`KnowledgeBasedContextManager`** (378行)
   - 参数映射规则来自知识库
   - 上下文压缩策略来自知识库

3. ✅ **`DynamicDecisionTree`** (421行)
   - 决策分支规则来自知识库
   - 使用Ollama评估条件,决定下一步

4. ✅ **`KnowledgeDrivenDiagnosisEngine`** (427行)
   - 完全基于知识库的诊断流程
   - 零业务逻辑硬编码

## 清理计划

### 阶段1: 标记废弃文件(立即执行)

在以下文件顶部添加废弃标记:

1. **`backend/app/services/execution/parameter_generator.py`**
```python
"""
DEPRECATED: 该文件已被废弃
请使用: backend/app/services/diagnosis/context_manager.py::KnowledgeBasedContextManager
原因: 实现完全知识库驱动的参数映射,替代硬编码逻辑
废弃日期: 2024年
"""
```

2. **其他旧的诊断服务文件**(如果存在)

### 阶段2: 重构硬编码业务逻辑(2-3小时)

#### Task 1: 重构 `interface_knowledge_service.py` (2小时)

**文件**: `backend/app/services/knowledge/interface_knowledge_service.py`

**重构位置**: L303附近

**操作**:
1. 移除硬编码的关键词列表
2. 实现`analyze_problem_type()`方法
3. 使用Ollama+知识库动态分析

**测试**:
- 测试各种问题描述的分类准确性
- 验证知识库检索正确性

#### Task 2: 替换参数生成器调用(1小时)

**影响文件**: 所有调用`parameter_generator.py`的地方

**操作**:
1. 查找所有导入`parameter_generator`的代码
2. 替换为`context_manager.KnowledgeBasedContextManager`
3. 更新方法调用

**验证**:
- 确保参数映射功能正常
- 测试各种API间的参数传递

### 阶段3: 创建知识库文档(1小时)

#### 新增知识库文档: `problem_type_classification.md`

**目的**: 为问题类型分类提供知识库规则

**内容结构**:
```markdown
# 问题类型分类规则

## 概述
本文档定义如何从用户的问题描述中识别诊断类型。

## 分类体系

### 1. website_access (网站访问故障)
**特征关键词**:
- 网站、域名、URL、访问不了
- 打不开、无法访问、连接失败
- 网页、网站打不开

**典型问题描述**:
- "www.example.com打不开"
- "网站访问很慢"
- "无法连接到某个网站"

**诊断流程**: diagnosis_flow_website.md

### 2. network_connectivity (网络连通性)
...

### 3. service_health (服务健康检查)
...

## 分类决策规则

当收到问题描述时:
1. 首先匹配是否包含域名或URL → website_access
2. 其次匹配是否包含IP地址或网络相关 → network_connectivity
3. 最后匹配服务名称或端口 → service_health
4. 无法明确分类时,返回general_diagnosis

## 示例场景
...
```

**预计工作量**: 1小时

## 清理成果

### 量化指标

**清理前**:
- 硬编码业务判断: 2处
- 硬编码参数映射: 1个文件
- 硬编码关键词列表: 1个列表

**清理后**:
- 硬编码业务判断: 0处 ✅
- 知识库驱动决策: 100% ✅
- 新增知识库文档: 1个(问题类型分类)

### 架构改进

**改进前**:
```
用户问题 → 硬编码关键词匹配 → 固定诊断流程
```

**改进后**:
```
用户问题 → Ollama理解 → 知识库检索分类规则 → 动态诊断流程
```

## 验证清单

清理完成后,需要验证:

- [ ] 所有业务判断来自知识库
- [ ] 代码中无硬编码关键词列表
- [ ] 代码中无固定的决策分支
- [ ] 新增诊断类型只需添加知识库文档
- [ ] Ollama能正确理解各种问题描述
- [ ] 参数映射完全基于知识库规则

## 时间估算

| 任务 | 预计时间 |
|------|----------|
| 标记废弃文件 | 10分钟 |
| 重构问题类型分析 | 2小时 |
| 替换参数生成器 | 1小时 |
| 创建分类知识库 | 1小时 |
| 测试验证 | 1小时 |
| **总计** | **5小时** |

## 建议

1. **优先级**: 先完成问题类型分类的重构,因为它是诊断流程的入口
2. **测试**: 每个重构完成后立即测试,避免积累问题
3. **文档**: 更新相关文档,说明新的知识库驱动架构
4. **回滚**: 保留旧代码作为备份,确保可以快速回滚

## 下一步

1. ✅ 创建本清理报告
2. ⏳ 标记废弃文件
3. ⏳ 实现问题类型分类的知识库驱动版本
4. ⏳ 创建问题类型分类知识库文档
5. ⏳ 测试验证

---

**创建日期**: 2024年(后台任务)
**状态**: Task 3.1 执行中
