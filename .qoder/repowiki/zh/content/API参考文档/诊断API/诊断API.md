# 诊断API

<cite>
**本文档引用的文件**   
- [diagnosis.py](file://backend/app/api/v1/diagnosis.py)
- [diagnosis_stream.py](file://backend/app/api/v1/diagnosis_stream.py)
- [diagnosis_engine.py](file://backend/app/services/diagnosis/diagnosis_engine.py)
- [context_manager.py](file://backend/app/services/diagnosis/context_manager.py)
- [coordinator.py](file://backend/agents/coordinator.py)
- [diagnosis_agent.py](file://backend/agents/diagnosis_agent.py)
- [llm_service.py](file://backend/app/services/llm/llm_service.py)
</cite>

## 目录
1. [简介](#简介)
2. [普通诊断接口](#普通诊断接口)
3. [流式诊断接口](#流式诊断接口)
4. [诊断上下文与会话管理](#诊断上下文与会话管理)
5. [多智能体协作诊断引擎](#多智能体协作诊断引擎)
6. [客户端流式读取示例](#客户端流式读取示例)
7. [连接超时与中断处理](#连接超时与中断处理)

## 简介
诊断API提供两种核心接口：普通诊断（POST /diagnosis）和流式诊断（GET /diagnosis/stream），用于实现智能运维问题的自动化诊断。系统基于多智能体协作架构，通过知识驱动的诊断引擎协调诊断、知识、执行和分析等智能体，实现从问题分析到解决方案生成的完整诊断流程。流式接口采用SSE（Server-Sent Events）技术，支持实时流式响应，确保诊断过程的实时性和交互性。

## 普通诊断接口
普通诊断接口通过POST请求提交诊断请求，返回完整的诊断结果。请求体包含诊断类型和用户输入参数，后端通过知识库驱动的诊断引擎执行诊断流程，返回包含诊断结论、步骤和诊断路径的完整诊断报告。

**请求示例**
```http
POST /api/v1/diagnosis HTTP/1.1
Content-Type: application/json

{
  "diagnosis_type": "website_access",
  "user_input": {
    "domain": "www.example.com"
  }
}
```

**响应示例**
```json
{
  "diagnosis_id": "uuid",
  "diagnosis_type": "website_access",
  "status": "completed",
  "conclusion": "诊断结论",
  "steps": [...],
  "diagnosis_path": [...],
  "context": {...}
}
```

**Section sources**
- [diagnosis_engine.py](file://backend/app/services/diagnosis/diagnosis_engine.py#L23-L425)

## 流式诊断接口
流式诊断接口基于SSE（Server-Sent Events）实现，支持实时流式响应。客户端通过GET请求建立长连接，服务器以chunked传输编码方式逐步发送诊断结果，包括思考状态、token流、下一步建议等。

### SSE实现机制
- **Content-Type**: `text/event-stream`
- **传输编码**: `chunked`
- **响应头**: 包含`Cache-Control: no-cache`、`Connection: keep-alive`和`X-Accel-Buffering: no`以禁用缓冲
- **事件流格式**: 每个数据块以`data: {json}`格式发送，以`\n\n`分隔

### 响应数据格式
流式响应包含多种类型的数据块：
- **thinking**: 思考状态，包含处理进度
- **token**: LLM生成的token流
- **next_step**: 下一步建议，包含分析、步骤描述和置信度
- **error**: 错误信息
- **complete**: 处理完成信号

**请求示例**
```http
GET /api/v1/diagnosis/stream?session_id=123&message=网站无法访问 HTTP/1.1
Accept: text/event-stream
```

**流式响应示例**
```text
data: {"type": "thinking", "status": "analyzing", "message": "正在分析问题...", "progress": 10}

data: {"type": "thinking", "status": "processing", "message": "调用智能体处理...", "progress": 30}

data: {"type": "token", "token": "根据", "is_complete": false}

data: {"type": "token", "token": "您描述的问题", "is_complete": false}

data: {"type": "next_step", "analysis": "网站无法访问可能由DNS解析问题导致", "step": {"description": "执行DNS解析", "command": "nslookup www.example.com"}, "confidence": 0.8, "status": "continue"}

data: [DONE]
```

**Section sources**
- [diagnosis.py](file://backend/app/api/v1/diagnosis.py#L500-L700)
- [coordinator.py](file://backend/agents/coordinator.py#L115-L259)

## 诊断上下文与会话管理
系统通过会话ID（session_id）维护诊断上下文，确保诊断过程的连续性和状态一致性。每个会话包含问题描述、诊断状态、步骤历史和上下文信息，支持跨请求的状态保持。

### 上下文维护机制
- **会话创建**: 通过`/sessions`接口创建诊断会话，返回会话ID
- **上下文更新**: 每次诊断步骤执行后，更新会话上下文中的关键信息
- **上下文压缩**: 定期压缩上下文以防止过大，保留决策关键信息
- **会话关联**: 所有诊断请求通过会话ID关联到特定会话

### 会话关联方式
客户端在首次诊断请求中创建会话，获取会话ID，后续所有请求（包括流式诊断）均需携带该会话ID，确保诊断过程的连续性。

**Section sources**
- [diagnosis.py](file://backend/app/api/v1/diagnosis.py#L100-L200)
- [context_manager.py](file://backend/app/services/diagnosis/context_manager.py#L1-L573)

## 多智能体协作诊断引擎
诊断引擎采用多智能体协作架构，由协调器（AgentCoordinator）管理诊断、知识、执行和分析等智能体的协作。诊断过程通过`KnowledgeDrivenDiagnosisEngine`驱动，实现知识库驱动的动态诊断流程。

### 核心组件
- **诊断智能体（DiagnosisAgent）**: 负责整体诊断流程的协调
- **知识智能体（KnowledgeAgent）**: 提供知识库检索和信息提取
- **执行智能体（ExecutionAgent）**: 执行诊断命令和操作
- **分析智能体（AnalysisAgent）**: 分析执行结果和日志

### 诊断流程
1. **问题分析**: 诊断智能体分析用户问题描述
2. **知识检索**: 知识智能体从知识库检索相关信息
3. **执行决策**: 执行智能体执行诊断命令
4. **结果分析**: 分析智能体分析执行结果
5. **下一步建议**: 诊断智能体生成下一步建议

```mermaid
graph TD
A[用户请求] --> B(诊断智能体)
B --> C{协调诊断流程}
C --> D[知识智能体]
C --> E[执行智能体]
C --> F[分析智能体]
D --> G[知识库检索]
E --> H[执行诊断命令]
F --> I[分析执行结果]
G --> C
H --> C
I --> C
C --> J[生成诊断建议]
J --> K[返回响应]
```

**Diagram sources**
- [coordinator.py](file://backend/agents/coordinator.py#L455-L460)
- [diagnosis_agent.py](file://backend/agents/diagnosis_agent.py#L12-L461)

**Section sources**
- [diagnosis_engine.py](file://backend/app/services/diagnosis/diagnosis_engine.py#L23-L425)
- [coordinator.py](file://backend/agents/coordinator.py#L115-L259)

## 客户端流式读取示例
以下示例展示如何使用Python requests和JavaScript fetch读取流式诊断响应。

### Python requests示例
```python
import requests
import json

def stream_diagnosis(session_id, message):
    url = f"http://localhost:8000/api/v1/diagnosis/stream"
    params = {
        "session_id": session_id,
        "message": message
    }
    
    response = requests.get(url, params=params, stream=True)
    
    for line in response.iter_lines():
        if line:
            line = line.decode('utf-8')
            if line.startswith('data:'):
                data = line[5:].strip()
                if data == '[DONE]':
                    print("诊断完成")
                    break
                else:
                    chunk = json.loads(data)
                    process_chunk(chunk)

def process_chunk(chunk):
    chunk_type = chunk.get('type')
    if chunk_type == 'thinking':
        print(f"思考中: {chunk.get('message')}")
    elif chunk_type == 'token':
        print(chunk.get('token'), end='', flush=True)
    elif chunk_type == 'next_step':
        print(f"\n下一步建议: {chunk.get('step', {}).get('description')}")
    elif chunk_type == 'error':
        print(f"错误: {chunk.get('message')}")
```

### JavaScript fetch示例
```javascript
async function streamDiagnosis(sessionId, message) {
    const url = new URL('http://localhost:8000/api/v1/diagnosis/stream');
    url.searchParams.append('session_id', sessionId);
    url.searchParams.append('message', message);
    
    const response = await fetch(url);
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    
    let buffer = '';
    
    while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        
        buffer += decoder.decode(value, { stream: true });
        
        const lines = buffer.split('\n\n');
        buffer = lines.pop(); // 保留不完整的最后一行
        
        for (const line of lines) {
            if (line.startsWith('data:')) {
                const data = line.substring(5).trim();
                if (data === '[DONE]') {
                    console.log('诊断完成');
                    return;
                } else {
                    const chunk = JSON.parse(data);
                    processChunk(chunk);
                }
            }
        }
    }
}

function processChunk(chunk) {
    const chunkType = chunk.type;
    switch (chunkType) {
        case 'thinking':
            console.log(`思考中: ${chunk.message}`);
            break;
        case 'token':
            process.stdout.write(chunk.token);
            break;
        case 'next_step':
            console.log(`\n下一步建议: ${chunk.step.description}`);
            break;
        case 'error':
            console.log(`错误: ${chunk.message}`);
            break;
    }
}
```

**Section sources**
- [diagnosis.py](file://backend/app/api/v1/diagnosis.py#L500-L700)
- [llm_service.py](file://backend/app/services/llm/llm_service.py#L249-L297)

## 连接超时与中断处理
系统通过多种机制处理连接超时与中断，确保诊断过程的稳定性和可靠性。

### 超时处理
- **客户端超时**: 建议设置合理的请求超时时间（如30秒）
- **服务器超时**: 后端配置适当的超时设置，避免长时间挂起
- **重连策略**: 客户端在连接中断后应实现指数退避重连

### 中断处理
- **连接中断**: 服务器在连接中断时自动清理相关资源
- **会话恢复**: 客户端可通过会话ID恢复中断的诊断会话
- **状态同步**: 重连后同步最新诊断状态，避免重复处理

**Section sources**
- [diagnosis.py](file://backend/app/api/v1/diagnosis.py#L500-L700)
- [coordinator.py](file://backend/agents/coordinator.py#L115-L259)