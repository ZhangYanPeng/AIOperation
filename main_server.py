#!/usr/bin/env python3
"""
运维智能诊断系统 - 正式主程序（数据库版本）
从数据库加载真实数据，不包含假数据
"""

import sys
import os
import time
import asyncio
from datetime import datetime
from pathlib import Path
from fastapi import FastAPI, HTTPException, Query, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
import uvicorn
import json
import httpx
import asyncpg
from contextlib import asynccontextmanager

# 添加项目路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# 数据库连接池
db_pool = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    global db_pool
    
    # 启动时创建数据库连接池
    print("🔌 初始化数据库连接...")
    try:
        db_pool = await asyncpg.create_pool(
            "postgresql://user:pass@localhost:5432/diagnosis",
            min_size=1,
            max_size=10
        )
        print("✅ 数据库连接池创建成功")
    except Exception as e:
        print(f"❌ 数据库连接失败: {e}")
        sys.exit(1)
    
    yield
    
    # 关闭时清理
    if db_pool:
        await db_pool.close()
        print("🔌 数据库连接池已关闭")

# 创建 FastAPI 应用
app = FastAPI(
    title="运维智能诊断系统",
    version="2.0.0",
    description="基于数据库的智能诊断系统",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# 配置 CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 知识库API基础URL
KNOWLEDGE_API_BASE = "http://localhost:8003"

@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "运维智能诊断系统 - 正式版本",
        "version": "2.0.0",
        "docs": "/docs",
        "health": "/api/v1/health",
        "features": [
            "真实数据库存储",
            "智能知识库检索",
            "Ollama AI分析",
            "流式诊断对话"
        ]
    }

@app.get("/api/v1/health")
async def health_check():
    """健康检查接口"""
    # 检查数据库连接
    db_healthy = False
    if db_pool:
        try:
            async with db_pool.acquire() as conn:
                await conn.fetchval("SELECT 1")
                db_healthy = True
        except:
            db_healthy = False
    
    # 检查知识库服务
    knowledge_healthy = False
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{KNOWLEDGE_API_BASE}/health")
            knowledge_healthy = response.status_code == 200
    except:
        knowledge_healthy = False
    
    return {
        "status": "healthy" if (db_healthy and knowledge_healthy) else "degraded",
        "service": "AI Operation System",
        "version": "2.0.0",
        "dependencies": {
            "database": "healthy" if db_healthy else "unhealthy",
            "knowledge_service": "healthy" if knowledge_healthy else "unhealthy"
        }
    }

# 数据模型
class DiagnosisSessionCreate(BaseModel):
    problem_description: str
    initial_context: Optional[Dict[str, Any]] = None

class StreamChatRequest(BaseModel):
    message: str
    message_type: str = "user"
    context: Optional[Dict[str, Any]] = None

# 认证API（简化版）
@app.post("/api/v1/auth/login")
async def login():
    """登录API"""
    return {
        "access_token": "database_token_12345",
        "token_type": "bearer",
        "expires_in": 3600,
        "user": {
            "id": "00000000-0000-0000-0000-000000000001",
            "username": "admin",
            "email": "admin@aioperation.com",
            "full_name": "System Administrator",
            "role": "admin",
            "is_active": True
        }
    }

@app.get("/api/v1/auth/me")
async def get_current_user():
    """获取当前用户信息"""
    return {
        "id": "00000000-0000-0000-0000-000000000001",
        "username": "admin",
        "email": "admin@aioperation.com",
        "full_name": "System Administrator",
        "role": "admin",
        "is_active": True
    }

# 诊断API
@app.post("/api/v1/diagnosis/sessions")
async def create_diagnosis_session(session_data: DiagnosisSessionCreate):
    """创建诊断会话 - 存储到数据库"""
    if not db_pool:
        raise HTTPException(status_code=503, detail="数据库不可用")
    
    try:
        async with db_pool.acquire() as conn:
            # 插入新会话到数据库
            session_id = await conn.fetchval("""
                INSERT INTO diagnosissession (user_id, problem_description, initial_context, status)
                VALUES ($1, $2, $3, $4)
                RETURNING id
            """, 
            "00000000-0000-0000-0000-000000000001",  # admin用户ID
            session_data.problem_description,
            json.dumps(session_data.initial_context or {}),
            "active"
            )
            
            # 获取创建的会话信息
            session = await conn.fetchrow("""
                SELECT id, problem_description, status, created_at, updated_at
                FROM diagnosissession 
                WHERE id = $1
            """, session_id)
            
            print(f"✅ 数据库会话创建成功: {session_id}")
            
            return {
                "id": str(session['id']),
                "title": session_data.problem_description[:50] + "...",
                "problem_description": session['problem_description'],
                "status": session['status'],
                "created_at": session['created_at'].isoformat(),
                "updated_at": session['updated_at'].isoformat(),
                "user_id": "00000000-0000-0000-0000-000000000001",
                "message_count": 0
            }
    except Exception as e:
        print(f"❌ 创建会话失败: {e}")
        raise HTTPException(status_code=500, detail=f"创建会话失败: {str(e)}")

@app.get("/api/v1/diagnosis/sessions")
async def get_diagnosis_sessions(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    status: Optional[str] = Query(None)
):
    """获取诊断会话列表 - 从数据库加载"""
    if not db_pool:
        raise HTTPException(status_code=503, detail="数据库不可用")
    
    try:
        async with db_pool.acquire() as conn:
            # 构建查询条件
            where_clause = "WHERE user_id = $1"
            params = ["00000000-0000-0000-0000-000000000001"]
            
            if status:
                where_clause += " AND status = $2"
                params.append(status)
            
            # 查询会话列表
            offset = (page - 1) * size
            sessions = await conn.fetch(f"""
                SELECT id, problem_description, status, created_at, updated_at,
                       (SELECT COUNT(*) FROM sessionmessage WHERE session_id = diagnosissession.id) as message_count
                FROM diagnosissession 
                {where_clause}
                ORDER BY created_at DESC
                LIMIT $${len(params)+1} OFFSET $${len(params)+2}
            """, *params, size, offset)
            
            # 查询总数
            total = await conn.fetchval(f"""
                SELECT COUNT(*) FROM diagnosissession {where_clause}
            """, *params)
            
            # 转换为响应格式
            session_list = []
            for session in sessions:
                session_list.append({
                    "id": str(session['id']),
                    "title": session['problem_description'][:50] + "...",
                    "problem_description": session['problem_description'],
                    "status": session['status'],
                    "created_at": session['created_at'].isoformat(),
                    "updated_at": session['updated_at'].isoformat(),
                    "user_id": "00000000-0000-0000-0000-000000000001",
                    "message_count": session['message_count']
                })
            
            return {
                "sessions": session_list,
                "total": total,
                "page": page,
                "size": size
            }
    except Exception as e:
        print(f"❌ 获取会话列表失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取会话列表失败: {str(e)}")

@app.get("/api/v1/diagnosis/sessions/{session_id}")
async def get_diagnosis_session_detail(session_id: str):
    """获取会话详情 - 从数据库加载"""
    if not db_pool:
        raise HTTPException(status_code=503, detail="数据库不可用")
    
    try:
        async with db_pool.acquire() as conn:
            # 获取会话信息
            session = await conn.fetchrow("""
                SELECT id, problem_description, status, created_at, updated_at
                FROM diagnosissession 
                WHERE id = $1 AND user_id = $2
            """, session_id, "00000000-0000-0000-0000-000000000001")
            
            if not session:
                raise HTTPException(status_code=404, detail="会话不存在")
            
            # 获取消息列表
            messages = await conn.fetch("""
                SELECT id, content, message_type, created_at
                FROM sessionmessage 
                WHERE session_id = $1
                ORDER BY created_at ASC
            """, session_id)
            
            message_list = []
            for msg in messages:
                message_list.append({
                    "id": str(msg['id']),
                    "content": msg['content'],
                    "message_type": msg['message_type'],
                    "created_at": msg['created_at'].isoformat(),
                    "sender_id": "system" if msg['message_type'] == 'assistant' else "user_123"
                })
            
            return {
                "session": {
                    "id": str(session['id']),
                    "title": session['problem_description'][:50] + "...",
                    "problem_description": session['problem_description'],
                    "status": session['status'],
                    "created_at": session['created_at'].isoformat(),
                    "updated_at": session['updated_at'].isoformat(),
                    "user_id": "00000000-0000-0000-0000-000000000001",
                    "message_count": len(message_list)
                },
                "messages": message_list
            }
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 获取会话详情失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取会话详情失败: {str(e)}")

async def search_knowledge_base(query: str, max_results: int = 3) -> List[Dict[str, Any]]:
    """从知识库检索相关内容"""
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{KNOWLEDGE_API_BASE}/api/v1/knowledge/documents/search",
                json={
                    "query": query,
                    "max_results": max_results,
                    "min_similarity": 0.0  # 降低相似度阈值以获得更多结果
                }
            )
            
            if response.status_code == 200:
                search_result = response.json()
                if search_result.get("success") or search_result.get("code") == 200:
                    data = search_result.get("data", {})
                    return data.get("documents") or data.get("results", [])
            
            return []
    except Exception as e:
        print(f"❌ 知识库检索失败: {e}")
        return []

async def execute_api_call(api_call: Dict[str, Any]) -> Dict[str, Any]:
    """执行API调用并返回结果"""
    try:
        method = api_call.get("method", "GET").upper()
        endpoint = api_call.get("endpoint", "")
        payload = api_call.get("payload", {})
        
        # 模拟网管系统的基础URL（实际使用时应该从配置文件加载）
        base_url = "http://localhost:8080/api/v1"  # 模拟网管系统地址
        full_url = f"{base_url}{endpoint}"
        
        print(f"🚀 执行API调用: {method} {full_url}")
        print(f"📝 请求参数: {json.dumps(payload, ensure_ascii=False)}")
        
        async with httpx.AsyncClient(timeout=10.0, verify=False) as client:
            try:
                if method == "GET":
                    response = await client.get(full_url, params=payload)
                elif method == "POST":
                    response = await client.post(full_url, json=payload)
                elif method == "PUT":
                    response = await client.put(full_url, json=payload)
                elif method == "DELETE":
                    response = await client.delete(full_url, params=payload)
                else:
                    raise Exception(f"不支持的HTTP方法: {method}")
                
                print(f"✅ API响应状态: {response.status_code}")
                
                if response.status_code == 200:
                    result_data = response.json()
                    print(f"📊 执行结果: {json.dumps(result_data, ensure_ascii=False)[:200]}...")
                    
                    return {
                        "success": True,
                        "status_code": response.status_code,
                        "data": result_data,
                        "execution_time": response.elapsed.total_seconds() if hasattr(response, 'elapsed') else 0,
                        "api_endpoint": full_url,
                        "method": method
                    }
                else:
                    error_text = response.text
                    print(f"❌ API调用失败: {response.status_code} - {error_text}")
                    
                    return {
                        "success": False,
                        "status_code": response.status_code,
                        "error": error_text,
                        "api_endpoint": full_url,
                        "method": method
                    }
                    
            except httpx.RequestError as e:
                print(f"❌ HTTP请求失败: {e}")
                return {
                    "success": False,
                    "error": f"HTTP请求失败: {str(e)}",
                    "api_endpoint": full_url,
                    "method": method
                }
                
    except Exception as e:
        print(f"❌ API执行异常: {e}")
        return {
            "success": False,
            "error": str(e),
            "api_endpoint": api_call.get("endpoint", ""),
            "method": api_call.get("method", "")
        }

@app.post("/api/v1/diagnosis/sessions/{session_id}/stream")
async def stream_diagnosis_chat(session_id: str, request_data: StreamChatRequest):
    """流式逐步诊断对话 - 集成知识库检索和逐步引导"""
    print(f"🚀 开始流式逐步诊断: session={session_id}")
    print(f"📝 用户消息: {request_data.message}")
    
    async def generate_stream():
        try:
            # 验证会话存在
            if not db_pool:
                raise Exception("数据库不可用")
            
            async with db_pool.acquire() as conn:
                session = await conn.fetchrow("""
                    SELECT id FROM diagnosissession 
                    WHERE id = $1 AND user_id = $2
                """, session_id, "00000000-0000-0000-0000-000000000001")
                
                if not session:
                    raise Exception("会话不存在")
                
                # 保存用户消息到数据库
                await conn.execute("""
                    INSERT INTO sessionmessage (session_id, message_type, content)
                    VALUES ($1, $2, $3)
                """, session_id, "user", request_data.message)
                
                # 获取会话历史消息（用于上下文）
                history_messages = await conn.fetch("""
                    SELECT message_type, content, created_at
                    FROM sessionmessage 
                    WHERE session_id = $1
                    ORDER BY created_at ASC
                """, session_id)
            
            # 第一步：从知识库检索相关内容
            yield f"data: {json.dumps({'type': 'thinking', 'message': '正在从知识库检索相关知识...'}, ensure_ascii=False)}\n\n"
            
            # 从知识库检索相关内容
            knowledge_results = await search_knowledge_base(request_data.message, max_results=5)
            
            if knowledge_results:
                knowledge_context = "\n\n".join([
                    f"【{doc.get('title', '未知文档')}】\n{doc.get('content', '')}"
                    for doc in knowledge_results
                ])
                print(f"📚 知识库检索结果: 找到{len(knowledge_results)}个相关文档")
                yield f"data: {json.dumps({'type': 'thinking', 'message': f'从知识库找到{len(knowledge_results)}个相关文档，正在分析...'}, ensure_ascii=False)}\n\n"
            else:
                knowledge_context = "暂未找到相关知识库内容，请基于常识进行诊断。"
                print("⚠️ 知识库检索无结果")
                yield f"data: {json.dumps({'type': 'thinking', 'message': '暂未找到相关知识库内容，基于常识进行诊断...'}, ensure_ascii=False)}\n\n"
            
            # 构建会话上下文
            previous_steps = []
            is_initial = True
            
            if len(history_messages) > 1:  # 有历史对话
                is_initial = False
                for msg in history_messages[:-1]:  # 排除刚刚插入的用户消息
                    if msg['message_type'] == 'user':
                        previous_steps.append({
                            'action': msg['content'],
                            'type': 'user_input'
                        })
            
            # 构建逐步诊断提示词
            if is_initial:
                system_prompt = f"""你是一个专业的网管API系统调用专家，采用逐步引导的方式调用网管系统接口进行故障诊断。

相关知识库内容：
{knowledge_context}

🚨 **关键约束规则** - 必须严格遵守：
1. 必须返回有效的JSON格式，不能返回纯文本
2. 必须包含api_call字段，不能返回command字段
3. 严格根据知识库中的内容选择合适的接口
4. 每个API调用都必须包含完整的请求参数

必须使用以下精确的JSON格式：
{{
  "analysis": "简要问题分析",
  "next_step": {{
    "description": "下一步API调用描述",
    "api_call": {{
      "method": "具体HTTP方法",
      "endpoint": "/具体接口路径",
      "payload": {{"参数名": "参数值"}}
    }},
    "execution_type": "auto",
    "tips": "API调用说明"
  }},
  "confidence": 0.8,
  "status": "continue"
}}

注意：不允许返回任何非 JSON 格式的内容！"""
                
                user_prompt = f"问题描述：{request_data.message}\n\n🔥 **必须遵守的API调用规则**：\n1. 对于“网站无法访问”问题，必须使用：POST /dns/resolve\n2. 对于“ping不通”问题，必须使用：POST /connectivity/ping\n3. 对于“端口检测”问题，必须使用：POST /connectivity/port-scan\n\n请根据知识库内容，返回正确的REST API调用。\n\n⚠️ **再次强调**：\n- DNS解析操作必须使用POST方法，端口必须是/dns/resolve\n- 绝对不能使用GET方法或/dns/lookup端口\n- 请确保method字段正确填写"
            else:
                system_prompt = f"""你是一个专业的运维工程师，正在进行逐步诊断。

相关知识库内容：
{knowledge_context}

根据执行结果，请给出下一步建议。返回JSON格式：
{{
  "analysis": "对执行结果的分析",
  "next_step": {{
    "description": "下一步具体操作描述",
    "command": "具体命令（如需要）",
    "execution_type": "auto",
    "tips": "执行说明"
  }},
  "confidence": 0.8,
  "status": "continue"
}}

如果问题已解决，请设置 status 为 "resolved"。"""
                
                # 构建步骤历史
                steps_history = "\n".join([
                    f"步骤{i+1}: {step.get('action', '未知操作')}"
                    for i, step in enumerate(previous_steps)
                ]) if previous_steps else "这是第一次交互"
                
                user_prompt = f"""原始问题：{history_messages[0]['content'] if history_messages else request_data.message}

已执行的步骤历史：
{steps_history}

用户刚刚提供的执行结果：
"{request_data.message}"

请基于用户提供的执行结果，分析当前状况并给出下一步建议："""
            
            # 第二步：调用Ollama进行逐步分析
            yield f"data: {json.dumps({'type': 'thinking', 'message': '正在调用Ollama AI进行逐步分析...'}, ensure_ascii=False)}\n\n"
            
            # 调用Ollama
            async with httpx.AsyncClient(timeout=120.0) as client:
                response = await client.post(
                    "http://localhost:11434/api/generate",
                    json={
                        "model": "qwen2:7b",
                        "prompt": f"{system_prompt}\n\n{user_prompt}",
                        "stream": True,
                        "options": {
                            "temperature": 0.3,
                            "top_p": 0.9,
                            "num_predict": 1000
                        }
                    }
                )
                
                if response.status_code != 200:
                    raise Exception(f"Ollama API调用失败: {response.status_code}")
                
                # 处理流式响应
                full_response = ""
                async for line in response.aiter_lines():
                    if line.strip():
                        try:
                            data = json.loads(line)
                            if "response" in data:
                                token = data["response"]
                                full_response += token
                                
                                # 添加模型输出日志（只记录有意义的token，过滤掉单个符号）
                                if len(token.strip()) > 0 and not token.strip() in ['{', '}', '"', ',', ':']:
                                    print(f"🤖 模型输出: {token.strip()}", end="", flush=True)
                                
                                chunk = {"type": "token", "token": token}
                                yield f"data: {json.dumps(chunk, ensure_ascii=False)}\n\n"
                                
                            if data.get("done", False):
                                print(f"\n🎯 模型完整输出: {full_response.strip()}")
                                # 尝试解析JSON响应
                                try:
                                    parsed_result = json.loads(full_response.strip())
                                    
                                    # 检查是否包含API调用
                                    next_step = parsed_result.get("next_step", {})
                                    if "api_call" in next_step and next_step.get("execution_type") == "auto":
                                        # 自动执行API调用
                                        yield f"data: {json.dumps({'type': 'thinking', 'message': '正在自动执行API调用...'}, ensure_ascii=False)}\n\n"
                                        
                                        api_call = next_step["api_call"]
                                        execution_result = await execute_api_call(api_call)
                                        
                                        # 生成包含执行结果的next_step事件
                                        enhanced_next_step_event = {
                                            "type": "next_step",
                                            "analysis": parsed_result.get("analysis", ""),
                                            "next_step": next_step,
                                            "execution_result": execution_result,
                                            "confidence": parsed_result.get("confidence", 0.5),
                                            "status": parsed_result.get("status", "continue")
                                        }
                                        yield f"data: {json.dumps(enhanced_next_step_event, ensure_ascii=False)}\n\n"
                                    else:
                                        # 生成普通的next_step事件（无自动执行）
                                        next_step_event = {
                                            "type": "next_step",
                                            "analysis": parsed_result.get("analysis", ""),
                                            "next_step": parsed_result.get("next_step", {}),
                                            "confidence": parsed_result.get("confidence", 0.5),
                                            "status": parsed_result.get("status", "continue")
                                        }
                                        yield f"data: {json.dumps(next_step_event, ensure_ascii=False)}\n\n"
                                    
                                except json.JSONDecodeError:
                                    # JSON解析失败，发送原始响应
                                    fallback_event = {
                                        "type": "next_step",
                                        "analysis": full_response,
                                        "next_step": {
                                            "description": "请手动分析上述建议",
                                            "command": "",
                                            "execution_type": "manual",
                                            "tips": "系统解析失败，请人工介入"
                                        },
                                        "confidence": 0.5,
                                        "status": "continue"
                                    }
                                    yield f"data: {json.dumps(fallback_event, ensure_ascii=False)}\n\n"
                                
                                # 保存AI响应到数据库
                                if db_pool:
                                    async with db_pool.acquire() as conn:
                                        await conn.execute("""
                                            INSERT INTO sessionmessage (session_id, message_type, content, model_name)
                                            VALUES ($1, $2, $3, $4)
                                        """, session_id, "assistant", full_response, "qwen2:7b")
                                        print(f"💾 已保存AI响应到数据库，内容长度: {len(full_response)} 字符")
                                
                                complete_chunk = {
                                    "type": "complete",
                                    "message": "逐步诊断完成",
                                    "model": "qwen2:7b",
                                    "knowledge_sources": len(knowledge_results),
                                    "diagnostic_mode": "step_by_step"
                                }
                                yield f"data: {json.dumps(complete_chunk, ensure_ascii=False)}\n\n"
                                break
                                
                        except json.JSONDecodeError as e:
                            print(f"⚠️ JSON解析失败: {e}")
                            continue
            
            yield "data: [DONE]\n\n"
            
        except Exception as e:
            print(f"❌ 流式诊断失败: {e}")
            error_chunk = {
                "type": "error",
                "message": f"诊断失败: {str(e)}"
            }
            yield f"data: {json.dumps(error_chunk, ensure_ascii=False)}\n\n"
    
    return StreamingResponse(
        generate_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
            "Access-Control-Allow-Headers": "*",
        }
    )

if __name__ == "__main__":
    print("🚀 启动运维智能诊断系统 - 正式版本（数据库版）...")
    print("📍 访问地址:")
    print("   - 主页: http://localhost:8000")
    print("   - API文档: http://localhost:8000/docs")
    print("   - 健康检查: http://localhost:8000/api/v1/health")
    print("\n💾 功能特性:")
    print("   ✅ 真实数据库存储")
    print("   ✅ 智能知识库检索")
    print("   ✅ Ollama AI分析")
    print("   ✅ 流式诊断对话")
    print("\n💡 确保PostgreSQL(5432)和知识库服务(8003)正在运行")
    
    try:
        uvicorn.run(
            "main_server:app",
            host="0.0.0.0",
            port=8000,
            reload=False,
            log_level="info"
        )
    except Exception as e:
        print(f"❌ 启动失败: {e}")
        sys.exit(1)