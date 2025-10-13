"""
诊断流式API - 简化版本
"""
import json
import uuid
from typing import Dict, Any, Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter()

class StreamChatRequest(BaseModel):
    """流式对话请求"""
    session_id: str
    message: str
    message_type: str = "user"
    context: Optional[Dict[str, Any]] = None

class DiagnosisSessionCreate(BaseModel):
    """创建诊断会话请求"""
    problem_description: str
    initial_context: Optional[Dict[str, Any]] = None

@router.post("/sessions")
async def create_diagnosis_session(
    session_data: DiagnosisSessionCreate
):
    """
    创建诊断会话 - 简化版
    """
    try:
        # 简化的会话创建
        session_id = str(uuid.uuid4())
        
        return {
            "id": session_id,
            "title": session_data.problem_description[:50] + ("..." if len(session_data.problem_description) > 50 else ""),
            "problem_description": session_data.problem_description,
            "status": "active",
            "created_at": "2024-01-01T00:00:00Z",
            "updated_at": "2024-01-01T00:00:00Z"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"创建会话失败: {str(e)}")

@router.post("/sessions/{session_id}/stream")
async def stream_chat(
    session_id: str,
    chat_request: StreamChatRequest
):
    """
    流式对话API - 简化版
    """
    return {
        "message": "流式诊断功能暂时不可用，认证已移除，系统正在优化中",
        "session_id": session_id,
        "status": "success"
    }

@router.get("/sessions/{session_id}")
async def get_diagnosis_session(
    session_id: str
):
    """获取诊断会话详情 - 简化版"""
    return {
        "id": session_id,
        "problem_description": "测试问题",
        "status": "completed",
        "created_at": "2024-01-01T00:00:00Z",
        "updated_at": "2024-01-01T00:00:00Z",
        "diagnosis_result": {"message": "诊断功能正在升级"}
    }