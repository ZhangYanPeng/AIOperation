# API扩展开发指南

<cite>
**本文档引用的文件**  
- [custom_tool.py](file://backend/app/api/v1/custom_tool.py)
- [diagnosis_engine.py](file://backend/app/services/diagnosis/diagnosis_engine.py)
- [execution_engine.py](file://backend/app/services/execution/execution_engine.py)
- [auth.py](file://backend/app/middleware/auth.py)
- [config.py](file://backend/app/core/config.py)
- [error_handler.py](file://backend/app/middleware/error_handler.py)
- [streaming.py](file://api/streaming.py)
- [manager.py](file://backend/app/api/websocket/manager.py)
- [api.ts](file://frontend/src/services/api.ts)
- [schemas.py](file://backend/app/models/schemas/__init__.py)
</cite>

## 目录
1. [项目结构](#项目结构)
2. [核心组件](#核心组件)
3. [API路由定义](#api路由定义)
4. [依赖注入与认证](#依赖注入与认证)
5. [请求/响应模型设计](#请求响应模型设计)
6. [服务层逻辑封装](#服务层逻辑封装)
7. [异常处理机制](#异常处理机制)
8. [前端集成](#前端集成)
9. [高级扩展](#高级扩展)
10. [最佳实践](#最佳实践)

## 项目结构

项目采用分层架构设计，主要分为API层、服务层和数据层。API层位于`backend/app/api/v1/`目录下，包含所有版本1的API路由模块。服务层位于`backend/app/services/`目录下，包含诊断、执行等核心业务逻辑。数据层位于`backend/app/models/`目录下，包含数据库模型和数据模式定义。

```mermaid
graph TD
A[API层] --> B[服务层]
B --> C[数据层]
D[前端] --> A
A --> E[WebSocket]
A --> F[流式响应]
subgraph "API层"
A1[custom_tool.py]
A2[diagnosis.py]
A3[execution.py]
end
subgraph "服务层"
B1[diagnosis_engine.py]
B2[execution_engine.py]
B3[cache_service.py]
end
subgraph "数据层"
C1[schemas.py]
C2[database.py]
end
```

**Diagram sources**
- [custom_tool.py](file://backend/app/api/v1/custom_tool.py)
- [diagnosis_engine.py](file://backend/app/services/diagnosis/diagnosis_engine.py)
- [execution_engine.py](file://backend/app/services/execution/execution_engine.py)

**Section sources**
- [custom_tool.py](file://backend/app/api/v1/custom_tool.py)
- [diagnosis_engine.py](file://backend/app/services/diagnosis/diagnosis_engine.py)

## 核心组件

系统核心组件包括诊断引擎、执行引擎和配置管理。诊断引擎负责故障诊断流程的执行，执行引擎负责命令和操作的执行，配置管理提供全局配置访问。

**Section sources**
- [diagnosis_engine.py](file://backend/app/services/diagnosis/diagnosis_engine.py)
- [execution_engine.py](file://backend/app/services/execution/execution_engine.py)
- [config.py](file://backend/app/core/config.py)

## API路由定义

在`api/v1`目录下创建新的路由模块，如`custom_tool.py`，使用FastAPI的APIRouter定义路由。

```python
from fastapi import APIRouter

router = APIRouter()

@router.get("/custom-tool")
async def get_custom_tool():
    return {"message": "Custom tool endpoint"}
```

**Section sources**
- [custom_tool.py](file://backend/app/api/v1/custom_tool.py)

## 依赖注入与认证

使用FastAPI的Depends注入认证和配置依赖。通过`get_current_user_id`获取当前用户ID，通过`settings`获取配置。

```python
from fastapi import Depends
from app.middleware.auth import get_current_user_id
from app.core.config import settings

@router.get("/protected")
async def protected_endpoint(user_id: str = Depends(get_current_user_id)):
    return {"user_id": user_id, "config": settings.api}
```

**Section sources**
- [auth.py](file://backend/app/middleware/auth.py)
- [config.py](file://backend/app/core/config.py)

## 请求/响应模型设计

遵循现有命名规范设计请求/响应模型，参考`schemas`目录下的模式定义。

```python
from pydantic import BaseModel, Field
from typing import Optional

class CustomToolRequest(BaseModel):
    """自定义工具请求模型"""
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    enabled: bool = True

class CustomToolResponse(BaseModel):
    """自定义工具响应模型"""
    id: str
    name: str
    description: Optional[str]
    enabled: bool
    created_at: str
```

**Section sources**
- [schemas.py](file://backend/app/models/schemas/__init__.py)

## 服务层逻辑封装

服务层逻辑封装调用`diagnosis_engine.py`或`execution_engine.py`中的核心服务。

```python
from app.services.diagnosis.diagnosis_engine import KnowledgeDrivenDiagnosisEngine
from app.services.execution.execution_engine import ExecutionEngine

@router.post("/diagnose")
async def start_diagnosis(
    request: CustomToolRequest,
    diagnosis_engine: KnowledgeDrivenDiagnosisEngine = Depends(get_diagnosis_engine),
    execution_engine: ExecutionEngine = Depends(get_execution_engine)
):
    # 调用诊断引擎
    result = await diagnosis_engine.diagnose(
        diagnosis_type="custom",
        user_input={"request": request.dict()}
    )
    
    # 调用执行引擎
    if result.get("needs_execution"):
        execution_result = await execution_engine.execute_command(
            command=result["command"]
        )
        result["execution"] = execution_result
    
    return result
```

**Section sources**
- [diagnosis_engine.py](file://backend/app/services/diagnosis/diagnosis_engine.py)
- [execution_engine.py](file://backend/app/services/execution/execution_engine.py)

## 异常处理机制

系统采用统一的异常处理机制，通过`error_handler.py`中的中间件捕获和处理所有异常。

```mermaid
graph TD
A[请求] --> B{异常发生?}
B --> |是| C[捕获异常]
C --> D{异常类型}
D --> E[HTTP异常]
D --> F[验证异常]
D --> G[数据库异常]
D --> H[其他异常]
E --> I[返回4xx/5xx]
F --> J[返回422]
G --> K[返回409/500]
H --> L[返回500]
B --> |否| M[正常响应]
```

**Diagram sources**
- [error_handler.py](file://backend/app/middleware/error_handler.py)

**Section sources**
- [error_handler.py](file://backend/app/middleware/error_handler.py)

## 前端集成

将新API集成至前端服务层`api.ts`，并通过React组件调用。

```typescript
// src/services/api.ts
const api = axios.create({
  baseURL: process.env.REACT_APP_API_URL || 'http://localhost:8000/api/v1',
  timeout: 300000,
});

// src/services/customTool.ts
export const customToolService = {
  async getCustomTool() {
    const response = await api.get('/custom-tool');
    return response.data;
  },
  
  async createCustomTool(data: CustomToolRequest) {
    const response = await api.post('/custom-tool', data);
    return response.data;
  }
};

// src/components/CustomTool.tsx
import { customToolService } from '../services/customTool';

function CustomTool() {
  const [tool, setTool] = useState(null);
  
  useEffect(() => {
    customToolService.getCustomTool().then(setTool);
  }, []);
  
  return <div>{tool?.name}</div>;
}
```

**Section sources**
- [api.ts](file://frontend/src/services/api.ts)

## 高级扩展

### 流式响应
使用`streaming.py`实现流式响应，支持SSE（Server-Sent Events）。

```python
from fastapi.responses import StreamingResponse
import asyncio
import json

@router.post("/stream")
async def stream_response():
    async def generate():
        for i in range(5):
            yield f"data: {json.dumps({'chunk': i})}\n\n"
            await asyncio.sleep(1)
        yield "data: [DONE]\n\n"
    
    return StreamingResponse(generate(), media_type="text/event-stream")
```

### WebSocket事件推送
使用`websocket/manager.py`实现WebSocket事件推送。

```python
from fastapi import WebSocket
from app.api.websocket.manager import manager

@router.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    await manager.connect(websocket, session_id)
    try:
        while True:
            data = await websocket.receive_text()
            await manager.send_json_message(
                {"message": f"Echo: {data}"}, 
                session_id
            )
    except:
        manager.disconnect(websocket, session_id)
```

**Section sources**
- [streaming.py](file://api/streaming.py)
- [manager.py](file://backend/app/api/websocket/manager.py)

## 最佳实践

### Swagger UI验证
确保所有API端点都有完整的OpenAPI文档，包括请求/响应模型、状态码和示例。

### 请求日志追踪
使用中间件记录API请求日志，包含请求ID、URL、方法、状态码和处理时间。

### 性能监控埋点
在关键路径添加性能监控埋点，收集响应时间、吞吐量和错误率等指标。

```mermaid
graph TD
A[开始] --> B[记录开始时间]
B --> C[执行业务逻辑]
C --> D[记录结束时间]
D --> E[计算处理时间]
E --> F[上报监控指标]
F --> G[返回响应]
```

**Diagram sources**
- [metrics.py](file://backend/app/middleware/metrics.py)

**Section sources**
- [metrics.py](file://backend/app/middleware/metrics.py)