# API路径问题排查报告

## 问题现象

前端自动调用API时返回404错误：
```
POST http://localhost:8080/api/v1/network_management/dns_resolve
HTTP 404 Not Found
```

## 排查结果

### ✅ 1. 知识库文档正确

**文件**: `knowledge_base/flows/diagnosis_flow_website.md`

**定义的endpoint**:
```json
{
  "method": "POST",
  "endpoint": "/dns/resolve",
  "payload": {
    "domain": "{用户提供的域名}"
  }
}
```

### ✅ 2. 模拟网管配置正确

**文件**: `mock_services/simplified_network_api.py`

**实际端口**: `8080` ✅

**支持的路由**:
- `/dns/resolve` ✅ (主要路由)
- `/api/v1/dns/resolve` ✅ (兼容旧路径)
- `/ping/test` ✅
- `/http/check` ✅

### ❌ 3. LLM生成的endpoint错误

**LLM生成的路径**: `/network_management/dns_resolve` ❌

**问题**: 这个路径既不在知识库中，也不在模拟网管的路由表中！

## 问题根源分析

### 可能原因1: 知识库内容截断

LLM只接收了前1500字符的知识库内容，可能**第一步的API调用示例被截断了**。

**当前截取位置**:
```python
knowledge_content[:1500]  # 只取前1500字符
```

**解决方案**: 增加截取长度或优化截取逻辑

### 可能原因2: LLM自己编造

即使知识库内容正确，LLM也可能根据"常识"编造了一个看起来"更规范"的路径 `/network_management/dns_resolve`。

**解决方案**: 增强系统提示词的约束性

### 可能原因3: 知识库文档未正确加载

虽然文件内容正确，但可能Elasticsearch中存储的是旧版本。

**解决方案**: 重新上传知识库文档

## 下一步排查计划

### Step 1: 检查LLM实际收到的内容

在后端日志中查看：
```
📝 [LLM提示词] 即将发送给LLM的知识库内容
```

确认前1500字符中**是否包含**第一步的API调用示例。

### Step 2: 如果内容被截断

**方案A**: 增加截取长度
```python
knowledge_content[:3000]  # 增加到3000字符
```

**方案B**: 智能截取（只截取"第一步"部分）
```python
# 找到"第一步"的位置，截取到"第二步"之前
start = knowledge_content.find("### 第一步")
end = knowledge_content.find("### 第二步")
first_step_content = knowledge_content[start:end]
```

### Step 3: 如果内容完整但LLM仍编造

**方案A**: 使用Few-Shot示例
在系统提示词中添加正确和错误的对比示例。

**方案B**: 后处理验证
LLM生成结果后，验证endpoint是否在知识库中定义过，如果不存在则拒绝。

**方案C**: 使用更强的约束
在提示词中多次强调"一字不改地复制"。

## 临时解决方案

在模拟网管中**添加兼容路由**，支持LLM生成的错误路径：

```python
@app.post("/network_management/dns_resolve")
async def dns_resolve_wrong_path(request: DNSRequest):
    """兼容错误路径的DNS解析"""
    return SimplifiedDataGenerator.dns_resolve(request.domain)
```

但这**违反了"知识驱动设计原则"**，不推荐使用！

## 预期修复效果

修复后，LLM应该生成：
```json
{
  "method": "POST",
  "endpoint": "/dns/resolve",  // ✅ 正确
  "payload": {
    "domain": "dctri.com"
  }
}
```

前端调用：
```
POST http://localhost:8080/dns/resolve
```

模拟网管返回：
```json
{
  "status": "success",
  "domain": "dctri.com",
  "resolved_ips": ["93.184.216.xxx"],
  "primary_ip": "93.184.216.xxx",
  "response_time": 45
}
```

## 相关文件

- `knowledge_base/flows/diagnosis_flow_website.md` - 知识库定义
- `mock_services/simplified_network_api.py` - 模拟网管实现
- `backend/agents/knowledge_reader.py` - LLM调用逻辑
- `backend/agents/coordinator.py` - 参数映射逻辑
