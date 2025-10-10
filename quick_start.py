#!/usr/bin/env python3
"""
快速启动脚本 - 绕过所有Git冲突问题
"""

import sys
import os
import time
import asyncio
from datetime import datetime
from pathlib import Path
from fastapi import FastAPI, HTTPException, File, UploadFile, Form, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
import uvicorn
import json
import httpx

# 添加项目路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# 创建 FastAPI 应用
app = FastAPI(
    title="运维智能诊断系统",
    version="1.0.0",
    description="快速启动版本",
    docs_url="/docs",
    redoc_url="/redoc"
)

# 配置 CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "运维智能诊断系统 - 快速启动版本",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/api/v1/health"
    }

@app.get("/api/v1/health")
async def health_check():
    """健康检查接口"""
    return {
        "status": "healthy",
        "service": "AI Operation System",
        "version": "1.0.0"
    }

# 简单的认证API
@app.post("/api/v1/auth/register")
async def register():
    """注册API"""
    return {"message": "用户注册成功"}

@app.post("/api/v1/auth/login")
async def login():
    """登录API"""
    return {
        "access_token": "mock_token_12345",
        "token_type": "bearer",
        "expires_in": 3600,
        "user": {
            "id": "user_123",
            "username": "admin",
            "email": "admin@example.com",
            "full_name": "Administrator",
            "role": "admin",
            "is_active": True
        }
    }

@app.get("/api/v1/auth/me")
async def get_current_user():
    """获取当前用户信息"""
    return {
        "id": "user_123",
        "username": "admin",
        "email": "admin@example.com",
        "full_name": "Administrator",
        "role": "admin",
        "is_active": True
    }

# 知识库上传API - 核心功能
@app.post("/api/v1/knowledge/documents")
async def upload_knowledge_document(
    file: UploadFile = File(...),
    category: str = Form("general"),
    document_type: str = Form("markdown"),
    tags: str = Form(""),
    title: str = Form(None)
):
    """知识库文档上传"""
    
    print(f"📤 收到文件上传请求:")
    print(f"   文件名: {file.filename}")
    print(f"   文件大小: {file.size if hasattr(file, 'size') else 'unknown'}")
    print(f"   分类: {category}")
    print(f"   文档类型: {document_type}")
    print(f"   标签: {tags}")
    print(f"   标题: {title}")
    
    # 模拟读取文件内容
    try:
        content = await file.read()
        file_size = len(content)
        print(f"   实际文件大小: {file_size} 字节")
        
        # 模拟成功的上传响应
        return {
            "success": True,
            "code": 200,
            "message": "文档上传成功",
            "data": {
                "document_id": f"doc_{int(time.time())}",
                "filename": file.filename,
                "size": file_size,
                "upload_time": datetime.now().isoformat(),
                "status": "uploaded",
                "category": category,
                "document_type": document_type
            }
        }
    except Exception as e:
        print(f"❌ 文件上传失败: {e}")
        return {
            "success": False,
            "code": 500,
            "message": f"文件上传失败: {str(e)}"
        }

# 诊断相关的数据模型
class DiagnosisSessionCreate(BaseModel):
    problem_description: str
    initial_context: Optional[Dict[str, Any]] = None

class StreamChatRequest(BaseModel):
    message: str
    message_type: str = "user"
    context: Optional[Dict[str, Any]] = None

# 简单的诊断API
@app.post("/api/v1/diagnosis/sessions")
async def create_diagnosis_session(session_data: DiagnosisSessionCreate):
    """创建诊断会话"""
    print(f"📝 CREATE SESSION: Received request")
    print(f"📝 CREATE SESSION: Problem: {session_data.problem_description}")
    print(f"📝 CREATE SESSION: Context: {session_data.initial_context}")
    
    session_id = f"session_{int(time.time())}"
    
    return {
        "id": session_id,
        "title": session_data.problem_description[:50] + "...",
        "problem_description": session_data.problem_description,
        "status": "active",
        "created_at": datetime.now().isoformat(),
        "updated_at": datetime.now().isoformat(),
        "user_id": "user_123",
        "message_count": 1
    }

@app.get("/api/v1/diagnosis/sessions")
async def get_diagnosis_sessions(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    status: Optional[str] = Query(None)
):
    """获取诊断会话列表"""
    # 模拟会话数据
    return {
        "sessions": [
            {
                "id": "session_123",
                "title": "网络连接问题诊断",
                "problem_description": "服务器无法连接到外网",
                "status": "active",
                "created_at": "2025-10-10T10:00:00Z",
                "updated_at": "2025-10-10T10:30:00Z",
                "user_id": "user_123",
                "message_count": 5
            }
        ],
        "total": 1,
        "page": page,
        "size": size
    }

@app.get("/api/v1/diagnosis/sessions/{session_id}")
async def get_diagnosis_session_detail(session_id: str):
    """获取会话详情"""
    return {
        "session": {
            "id": session_id,
            "title": "网络连接问题诊断",
            "problem_description": "服务器无法连接到外网",
            "status": "active",
            "created_at": "2025-10-10T10:00:00Z",
            "updated_at": "2025-10-10T10:30:00Z",
            "user_id": "user_123",
            "message_count": 5
        },
        "messages": [
            {
                "id": "msg_1",
                "content": "服务器无法连接到外网，请帮助诊断",
                "message_type": "user",
                "created_at": "2025-10-10T10:00:00Z",
                "sender_id": "user_123"
            },
            {
                "id": "msg_2",
                "content": "我来帮您诊断网络连接问题。首先，让我们检查一下网络配置...",
                "message_type": "assistant",
                "created_at": "2025-10-10T10:01:00Z",
                "sender_id": "system"
            }
        ]
    }

@app.post("/api/v1/diagnosis/sessions/{session_id}/stream")
async def stream_diagnosis_chat(session_id: str, request_data: StreamChatRequest):
    """流式诊断对话 - 集成真实Ollama模型"""
    print(f"🚀 POST SSE: Starting stream for session {session_id}")
    print(f"🚀 POST SSE: Message: {request_data.message}")
    print(f"🤖 使用真实Ollama qwen2:7b模型进行诊断")
    
    async def generate_stream():
        try:
            # 构建专业的运维诊断提示词
            system_prompt = """你是一个专业的运维工程师，擅长诊断和解决各种系统问题。

重要：必须严格按照以下JSON格式返回诊断建议！

可用的自动化API接口：
1. 网络检测：GET /network/connectivity/check
2. SMB服务检测：GET /network/services/smb/check  
3. 端口扫描：GET /network/ports/scan
4. 共享文件夹检测：GET /network/shares/check
5. 防火墙规则检查：GET /security/firewall/rules

严格的JSON响应格式（必须完全符合）：
{
  "analysis": "简要分析问题的可能原因（1-2句话）",
  "next_step": {
    "description": "具体的下一步操作描述",
    "execution_type": "auto",
    "auto_command": {
      "api_endpoint": "/network/services/smb/check",
      "method": "GET",
      "parameters": {
        "target_ip": "192.168.1.100",
        "check_connectivity": true,
        "check_service_status": true
      }
    },
    "expected_result": "返回SMB服务状态和网络连通性检测结果"
  }
}

关键规则：
1. execution_type为"auto"时，不能包含manual_steps字段
2. parameters必须包含具体值，不能使用占位符
3. expected_result必须是字符串，不能是对象
4. 优先使用SMB相关API解决共享文件夹问题
5. target_ip如果未提供，默认使用192.168.1.100

请严格按照上述格式返回有效的JSON。"""
            
            # 构建用户问题
            user_prompt = f"问题描述：{request_data.message}\n\n请分析此问题并返回JSON格式的诊断建议，优先提供可自动执行的操作。"
            
            # 调用Ollama API
            async with httpx.AsyncClient(timeout=120.0) as client:
                response = await client.post(
                    "http://localhost:11434/api/generate",
                    json={
                        "model": "qwen2:7b",
                        "prompt": f"{system_prompt}\n\n{user_prompt}",
                        "stream": True,
                        "options": {
                            "temperature": 0.7,
                            "top_p": 0.9,
                            "num_predict": 2000
                        }
                    }
                )
                
                if response.status_code != 200:
                    raise Exception(f"Ollama API调用失败: {response.status_code}")
                
                # 发送开始信号
                yield f"data: {json.dumps({'type': 'thinking', 'message': '正在调用Ollama qwen2:7b模型进行诊断...'}, ensure_ascii=False)}\n\n"
                
                # 处理流式响应
                full_response = ""
                async for line in response.aiter_lines():
                    if line.strip():
                        try:
                            data = json.loads(line)
                            if "response" in data:
                                token = data["response"]
                                full_response += token
                                
                                # 发送token
                                chunk = {
                                    "type": "token",
                                    "token": token
                                }
                                yield f"data: {json.dumps(chunk, ensure_ascii=False)}\n\n"
                                
                            if data.get("done", False):
                                # 完成信号
                                complete_chunk = {
                                    "type": "complete",
                                    "message": "诊断完成",
                                    "model": "qwen2:7b",
                                    "total_tokens": len(full_response.split())
                                }
                                yield f"data: {json.dumps(complete_chunk, ensure_ascii=False)}\n\n"
                                break
                                
                        except json.JSONDecodeError as e:
                            print(f"⚠️ JSON解析失败: {e}, 原始数据: {line}")
                            continue
            
            # 发送结束信号
            yield "data: [DONE]\n\n"
            
        except Exception as e:
            print(f"🚀 POST SSE: Stream error: {str(e)}")
            error_chunk = {
                "type": "error",
                "message": f"调用Ollama模型失败: {str(e)}",
                "details": "请确保Ollama服务正在运行且qwen2:7b模型已加载"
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
async def get_documents():
    """获取文档列表"""
    return {
        "code": 200,
        "message": "success",
        "data": {
            "documents": [
                {
                    "id": "doc_test_123",
                    "title": "测试文档",
                    "file_name": "test_document.md",
                    "category": "interfaces",
                    "tags": ["test"],
                    "file_size": 1024,
                    "upload_time": "2025-10-10T10:00:00Z",
                    "status": "completed"
                }
            ],
            "total": 1
        }
    }

if __name__ == "__main__":
    print("🚀 启动快速版运维智能诊断系统...")
    print("📍 访问地址:")
    print("   - 主页: http://localhost:8000")
    print("   - API文档: http://localhost:8000/docs")
    print("   - 健康检查: http://localhost:8000/api/v1/health")
    print("   - 知识库上传: POST http://localhost:8000/api/v1/knowledge/documents/upload")
    print("\n💡 这是一个简化版本，主要用于测试知识库上传功能")
    
    try:
        uvicorn.run(
            "quick_start:app",
            host="0.0.0.0",
            port=8000,
            reload=False,  # 禁用reload避免文件监听问题
            log_level="info"
        )
    except Exception as e:
        print(f"❌ 启动失败: {e}")
        sys.exit(1)