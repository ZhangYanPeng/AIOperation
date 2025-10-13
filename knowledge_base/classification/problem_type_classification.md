# 问题类型自动分类规则

## 文档概述

本文档定义了智能诊断系统如何从用户的自然语言问题描述中自动识别诊断类型。

**核心原则**:
- 基于语义理解,而非关键词匹配
- 支持模糊描述和口语化表达
- 可扩展的分类体系

**目标用户**: Ollama AI模型

**版本**: 1.0

---

## 支持的诊断类型

### 1. website_access (网站访问故障诊断)

**适用场景**: 用户无法访问特定网站或网页

**典型特征**:
- 包含域名、URL或网址
- 描述访问问题(打不开、无法访问、加载失败等)
- 涉及网页、网站、页面等概念

**典型问题描述示例**:
```
✅ "www.example.com打不开"
✅ "无法访问https://www.google.com"
✅ "网站www.baidu.com加载很慢"
✅ "打开www.taobao.com显示连接失败"
✅ "example.com的网页无法显示"
✅ "访问某个网站时浏览器提示无法连接"
```

**用户输入模式**:
- `<域名/URL> + <访问问题>`
- `无法访问 + <域名/URL>`
- `<网站> + <性能/可用性问题>`

**诊断流程**: `web_site_diagnosis_example.md`

**初始参数**: 
- `domain`: 从问题描述中提取的域名
- 如果是完整URL,提取主机部分作为domain

---

### 2. network_connectivity (网络连通性诊断)

**适用场景**: 检查与特定IP地址或主机的网络连通性

**典型特征**:
- 包含IP地址(IPv4或IPv6)
- 描述网络连接问题(ping不通、无法连接等)
- 涉及网络、连接、通信等概念
- 不特指网站访问

**典型问题描述示例**:
```
✅ "ping 8.8.8.8不通"
✅ "无法连接到服务器192.168.1.100"
✅ "测试与10.0.0.1的网络连通性"
✅ "检查能否ping通某个IP"
✅ "网络连接有问题"
✅ "到某台服务器的连接总是超时"
```

**用户输入模式**:
- `ping + <IP地址/主机名>`
- `<IP地址> + <连通性问题>`
- `网络连接 + <目标>`
- `无法连接 + <IP/主机名>`

**诊断流程**: `diagnosis_flow_network_connectivity.md` (待创建)

**初始参数**:
- `target`: IP地址或主机名

---

### 3. service_health (服务健康检查)

**适用场景**: 检查特定服务或端口的可用性

**典型特征**:
- 包含服务名称(HTTP、SSH、MySQL等)
- 包含端口号
- 描述服务状态问题(无法启动、连接被拒绝等)

**典型问题描述示例**:
```
✅ "检查MySQL服务是否正常"
✅ "80端口无法访问"
✅ "SSH服务连接不上"
✅ "测试服务器的3306端口是否开放"
✅ "HTTP服务好像挂了"
```

**用户输入模式**:
- `<服务名> + <状态问题>`
- `<端口号> + <可用性>`
- `检查/测试 + <服务>`

**诊断流程**: `diagnosis_flow_service_health.md` (待创建)

**初始参数**:
- `service_name`: 服务名称
- `port`: 端口号(如果提供)
- `host`: 目标主机(IP或域名)

---

### 4. general_diagnosis (通用诊断)

**适用场景**: 问题描述不明确,或不属于上述特定类型

**典型特征**:
- 问题描述模糊或过于宽泛
- 包含多个可能的问题点
- 需要进一步澄清

**典型问题描述示例**:
```
⚠️ "网络有问题"
⚠️ "系统不太正常"
⚠️ "帮我诊断一下"
⚠️ "出了点故障"
```

**处理方式**: 引导用户提供更具体的信息

---

## 分类决策规则

### 优先级规则

当分析问题描述时,按以下优先级匹配:

1. **第一优先级: 域名/URL特征**
   - 如果问题描述包含域名(如`www.example.com`)
   - 或包含URL(如`https://...`)
   - → 分类为`website_access`

2. **第二优先级: IP地址特征**
   - 如果问题描述包含IP地址
   - 且不涉及网站访问
   - → 分类为`network_connectivity`

3. **第三优先级: 服务/端口特征**
   - 如果问题描述包含具体服务名称或端口号
   - 且不涉及网站访问
   - → 分类为`service_health`

4. **默认分类**
   - 如果无法明确匹配上述类型
   - → 分类为`general_diagnosis`

### 语义理解要点

**理解用户意图,而非简单匹配关键词**:

- "百度打不开" → `website_access` (baidu.com)
- "谷歌搜索不了" → `website_access` (google.com)
- "淘宝网无法登录" → `website_access` (taobao.com)
- "公司内网无法访问" → `network_connectivity` (需要进一步询问目标IP)
- "数据库连不上" → `service_health` (MySQL/PostgreSQL等)

**处理歧义**:

如果问题描述同时包含多个特征:
- "www.example.com的80端口访问不了"
  → `website_access` (优先级1,因为包含域名)
  
- "服务器192.168.1.100的网站打不开"
  → `website_access` (明确提到"网站")

**域名提取规则**:

从问题描述中提取域名时:
- 识别常见格式: `www.xxx.com`, `xxx.com`, `xxx.cn`, `xxx.com.cn`
- 识别URL: `http://...`, `https://...`
- 处理口语化表达: "百度"→"baidu.com", "淘宝"→"taobao.com"

**常见品牌映射**:
```
百度 → baidu.com
谷歌 → google.com
淘宝 → taobao.com
京东 → jd.com
微博 → weibo.com
知乎 → zhihu.com
B站 → bilibili.com
```

---

## 参数提取规则

分类确定后,需要从问题描述中提取初始参数。

### website_access 参数提取

**必需参数**: `domain`

**提取方法**:
1. 查找URL,提取host部分
   - `https://www.example.com/path` → `www.example.com`
   
2. 查找域名格式的文本
   - `www.example.com` → `www.example.com`
   - `example.com` → `example.com`
   
3. 品牌名称映射
   - "百度" → `baidu.com`
   - "淘宝网" → `taobao.com`

4. 如果无法提取,标记为`unknown_domain`,需要进一步询问

**示例**:
```
"www.google.com打不开" 
→ {"diagnosis_type": "website_access", "parameters": {"domain": "www.google.com"}}

"访问百度很慢"
→ {"diagnosis_type": "website_access", "parameters": {"domain": "baidu.com"}}
```

### network_connectivity 参数提取

**必需参数**: `target`

**提取方法**:
1. 查找IP地址(IPv4)
   - `ping 8.8.8.8不通` → `8.8.8.8`
   
2. 查找主机名
   - `无法连接到server01` → `server01`

3. 如果无法提取,标记为`unknown_target`

**示例**:
```
"ping 192.168.1.1超时"
→ {"diagnosis_type": "network_connectivity", "parameters": {"target": "192.168.1.1"}}
```

### service_health 参数提取

**可选参数**: `service_name`, `port`, `host`

**提取方法**:
1. 识别服务名称
   - "MySQL服务" → `service_name: "mysql"`
   - "HTTP服务" → `service_name: "http"`

2. 提取端口号
   - "80端口" → `port: 80`
   - "3306端口" → `port: 3306`

3. 提取目标主机(如果有)
   - "服务器192.168.1.100的MySQL" → `host: "192.168.1.100"`

---

## Ollama分析指导

### 输入格式

你将收到用户的问题描述，例如：
```
问题描述: www.baidu.com打不开
```

### 输出格式

请严格按照以下JSON格式输出分析结果：

```json
{
    "diagnosis_type": "website_access",
    "parameters": {
        "domain": "www.baidu.com"
    },
    "confidence": 0.95,
    "reasoning": "问题描述包含明确的域名'www.baidu.com'和访问问题'打不开'，符合网站访问故障诊断场景",
    "knowledge_doc": "web_site_diagnosis_example.md",
    "knowledge_base_query": "网站访问故障 诊断流程 website_access diagnosis",
    "expected_knowledge_docs": ["web_site_diagnosis_example.md", "diagnosis_flow_website.md"]
}
```

**字段说明**：
- `diagnosis_type`: 诊断类型(必需)
  - 可选值: `website_access`, `network_connectivity`, `service_health`, `general_diagnosis`
  
- `parameters`: 提取的初始参数(必需)
  - 不同类型有不同的参数要求
  - 如果无法提取，使用`"unknown_<param_name>"`
  
- `confidence`: 分类置信度(可选，0-1之间)
  - 0.9以上: 非常确定
  - 0.7-0.9: 较为确定
  - 0.5-0.7: 有一定把握
  - 0.5以下: 不太确定，建议使用`general_diagnosis`
  
- `reasoning`: 分类理由(可选，但建议提供)
  - 简要说明为什么做出这个分类决定

- `knowledge_doc`: 诊断流程文档名称(**新增，非常重要**)
  - 如果能明确诊断类型和对应的诊断文档，**必须**指定该字段
  - 这样可以直接使用该文档进行诊断，无需再次搜索知识库
  - 诊断类型与知识文档映射：
    - `website_access` → `"web_site_diagnosis_example.md"`
    - `network_connectivity` → `null` (暂无对应文档，需要搜索)
    - `service_health` → `null` (暂无对应文档，需要搜索)
    - `general_diagnosis` → `null` (需要搜索知识库)

- `knowledge_base_query`: 知识库查询关键词(新增，当`knowledge_doc`为`null`时使用)
  - 用于查找相关诊断文档的关键词
  - 应包含诊断类型和相关技术词汇

- `expected_knowledge_docs`: 预期的知识文档(新增，可选)
  - 列出可能包含相关诊断流程的文档名称

---

## 复杂场景处理

### 场景1: 包含多个信息点

**问题**: "公司网站www.example.com和邮件服务器都访问不了"

**分析**:
- 识别出两个问题: 网站访问 + 邮件服务
- 优先处理明确的域名相关问题

**输出**:
```
{
    "diagnosis_type": "website_access",
    "parameters": {
        "domain": "www.example.com"
    },
    "confidence": 0.9,
    "reasoning": "问题描述包含明确域名，优先诊断网站访问问题。邮件服务问题可在后续步骤中处理。",
    "knowledge_doc": "web_site_diagnosis_example.md",
    "knowledge_base_query": "网站访问故障 诊断流程",
    "expected_knowledge_docs": ["web_site_diagnosis_example.md"]
}
```

### 场景2: 模糊描述

**问题**: "网络不太好"

**分析**:
- 描述过于模糊,缺少具体目标

**输出**:
```
{
    "diagnosis_type": "general_diagnosis",
    "parameters": {},
    "confidence": 0.3,
    "reasoning": "问题描述过于模糊,缺少具体的诊断目标(域名、IP或服务名),需要进一步澄清。",
    "knowledge_doc": null,
    "knowledge_base_query": "网络问题 通用诊断 故障排查",
    "suggestion": "请提供更具体的信息,例如: 无法访问哪个网站?或者ping哪个IP地址不通?"
}
```

### 场景3: 口语化表达

**问题**: "上不了百度"

**分析**:
- "上不了"理解为"无法访问"
- "百度"映射为"baidu.com"

**输出**:
```
{
    "diagnosis_type": "website_access",
    "parameters": {
        "domain": "baidu.com"
    },
    "confidence": 0.95,
    "reasoning": "将'上不了百度'理解为无法访问baidu.com网站",
    "knowledge_doc": "web_site_diagnosis_example.md",
    "knowledge_base_query": "网站访问故障 诊断流程",
    "expected_knowledge_docs": ["web_site_diagnosis_example.md"]
}
```

---

## 验证示例

以下是20个测试用例,用于验证分类准确性:

### 网站访问故障 (website_access)

1. "www.google.com打不开" ✅
2. "访问https://www.taobao.com很慢" ✅
3. "example.com加载失败" ✅
4. "百度搜索不了" ✅ (→ baidu.com)
5. "知乎打不开了" ✅ (→ zhihu.com)

### 网络连通性 (network_connectivity)

6. "ping 8.8.8.8超时" ✅
7. "无法连接192.168.1.1" ✅
8. "测试到10.0.0.100的连通性" ✅
9. "server01 ping不通" ✅
10. "网络连接到服务器有问题" ⚠️ (需要询问IP)

### 服务健康检查 (service_health)

11. "MySQL服务连不上" ✅
12. "80端口无法访问" ✅
13. "检查SSH服务状态" ✅
14. "3306端口是否开放" ✅
15. "数据库服务挂了" ✅

### 通用诊断 (general_diagnosis)

16. "网络有问题" ⚠️ (模糊)
17. "帮我诊断一下" ⚠️ (模糊)
18. "系统不正常" ⚠️ (模糊)
19. "出故障了" ⚠️ (模糊)
20. "需要检查一下" ⚠️ (模糊)

---

## 更新日志

**版本1.0** (初始版本)
- 定义4种诊断类型
- 建立分类决策规则
- 提供20个验证示例

**计划增强**:
- 支持更多诊断类型
- 增加多语言支持
- 优化品牌名称映射表

---

**文档维护者**: AI Operation System Team  
**最后更新**: 2024年
