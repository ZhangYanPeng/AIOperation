# DNS参数占位符修复报告

## 问题描述

用户提问"我无法打开www.sdt.com"时，在自动执行DNS解析接口的过程中，前端显示的参数为：

```json
{
  "domain": "${domain}"
}
```

**问题原因**: 参数占位符 `${domain}` 没有被替换为实际的域名 `www.sdt.com`

## 根本原因分析

经过代码分析，发现问题出在两个地方：

### 1. 数据结构不匹配

**知识库读取器**（`knowledge_reader.py`）中LLM生成的结构：
```json
{
  "api_call": {
    "method": "POST",
    "endpoint": "/api/v1/dns/resolve",
    "payload": {
      "domain": "${domain}"
    }
  }
}
```

**协调器**（`coordinator.py`）中的参数替换逻辑：
```python
# ❌ 错误：尝试从 parameters 字段中替换
api_params = api_call.get("parameters", {})
```

**实际应该是**:
```python
# ✅ 正确：应该从 payload 字段中替换
api_payload = api_call.get("payload", {})
```

### 2. LLM提示词不够明确

提示词没有强调必须用实际值替换占位符，导致LLM可能生成包含占位符的输出。

## 修复方案

### 修复1: 更正协调器中的参数替换逻辑

**文件**: `d:\WorkSpace\AIOperation\backend\agents\coordinator.py`

**修改位置**: 第1110-1125行的 `_generate_next_step_from_knowledge` 方法

**修改内容**:
```python
# 替换参数占位符
api_call = next_step_info.get("api_call", {})
if api_call:
    # 注意：api_call结构中参数在payload字段，不是parameters字段
    api_payload = api_call.get("payload", {})
    # 替换域名参数
    if "domain" in parameters:
        for key, value in api_payload.items():
            if isinstance(value, str) and "${domain}" in value:
                api_payload[key] = value.replace("${domain}", parameters["domain"])
    
    # 替换其他可能的参数占位符（如target, url等）
    for param_name, param_value in parameters.items():
        placeholder = f"${{{param_name}}}"
        for key, value in list(api_payload.items()):
            if isinstance(value, str) and placeholder in value:
                api_payload[key] = value.replace(placeholder, param_value)
```

**改进点**:
1. 从 `api_call.get("parameters")` 改为 `api_call.get("payload")`
2. 添加了通用的占位符替换逻辑，支持 `${domain}`, `${target}`, `${url}` 等所有参数

### 修复2: 优化LLM提示词

**文件**: `d:\WorkSpace\AIOperation\backend\agents\knowledge_reader.py`

**修改位置**: 第135-173行的 `extract_first_step_with_llm` 方法

**修改内容**: 在system_prompt中增强关键注意事项

```python
关键注意事项：
1. api_call字段必须是对象，而不是字符串
2. 参数在payload字段中，不是parameters字段
3. 必须用实际值替换所有参数占位符（如${domain}、${target}等）  # ← 新增强调
4. analysis要简洁明了，包含📚 emoji
5. tips要详细说明这一步的作用和重要性
6. execution_type必须是auto（自动执行）或manual（手动执行）
```

## 测试验证

### 单元测试

创建了测试脚本 `test_dns_parameter_fix.py` 验证参数替换逻辑：

**测试场景**:
- 输入: `${domain}` 占位符，实际域名 `www.sdt.com`
- 预期输出: `www.sdt.com`

**测试结果**: ✅ **通过**

```
原始步骤信息（包含占位符）:
  api_call.payload: {'domain': '${domain}'}

参数替换后的步骤信息:
  api_call.payload: {'domain': 'www.sdt.com'}

[PASS] 域名参数已正确替换: www.sdt.com
```

### 预期效果

修复后，当用户询问"我无法打开www.sdt.com"时：

1. **问题分类**: 系统识别为 `website_access` 类型，提取域名 `www.sdt.com`
2. **知识库检索**: 找到诊断流程文档
3. **LLM提取步骤**: 生成第一步DNS解析步骤（包含payload）
4. **参数替换**: 后端将 `${domain}` 替换为 `www.sdt.com`
5. **前端显示**: 展示正确的参数值

```
🚀 正在自动执行

📍 执行说明: 验证域名解析是否正常工作

📡 API调用: POST /api/v1/dns/resolve

📋 参数: 
{
  "domain": "www.sdt.com"  ← 已正确替换
}

⏳ 正在执行中...
```

## 相关文件清单

### 修改的文件
1. `d:\WorkSpace\AIOperation\backend\agents\coordinator.py` - 修复参数替换逻辑
2. `d:\WorkSpace\AIOperation\backend\agents\knowledge_reader.py` - 优化LLM提示词

### 测试文件
- `d:\WorkSpace\AIOperation\test_dns_parameter_fix.py` - 参数替换测试脚本

### 涉及的知识库文档
- `knowledge_base/flows/diagnosis_flow_website.md` - 网站访问故障诊断流程
- `knowledge_base/parsing/api_parsing_dns.md` - DNS解析API规范

## 重启服务验证

修复完成后，请重启后端服务以加载更新的代码：

```bash
# Windows PowerShell
cd d:\WorkSpace\AIOperation
python backend/start_backend.py
```

然后在前端测试：
1. 输入: "我无法打开www.sdt.com"
2. 观察浏览器控制台和前端显示
3. 确认参数显示为 `"domain": "www.sdt.com"` 而不是 `"domain": "${domain}"`

## 总结

本次修复彻底解决了参数占位符未替换的问题：

✅ **核心问题**: 将参数替换从错误的 `parameters` 字段改为正确的 `payload` 字段  
✅ **通用性**: 支持所有类型的参数占位符（domain, target, url等）  
✅ **健壮性**: 添加了类型检查和安全的字符串替换  
✅ **测试验证**: 单元测试通过，确保逻辑正确

修复后的系统能够正确处理从问题描述到API调用的完整参数传递链路。
