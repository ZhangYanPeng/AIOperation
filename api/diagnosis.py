from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional, Dict, Any
from datetime import datetime
import uuid

router = APIRouter()


class DiagnosisRequest(BaseModel):
    """诊断请求模型"""
    problem_description: str
    environment_info: Optional[Dict[str, Any]] = None
    session_config: Optional[Dict[str, Any]] = None


class DiagnosisResponse(BaseModel):
    """诊断响应模型"""
    session_id: str
    initial_thoughts: str
    next_steps: list
    status: str = "created"


@router.post("/diagnosis/sessions", response_model=DiagnosisResponse)
async def create_diagnosis_session(request: DiagnosisRequest):
    """创建诊断会话"""
    
    # 生成会话 ID
    session_id = f"session_{uuid.uuid4().hex[:12]}"
    
    # 模拟初始分析
    initial_thoughts = f"根据您描述的问题：{request.problem_description}，我将为您进行系统性分析。"
    
    # 模拟生成执行步骤
    next_steps = [
        {
            "step_id": "step_1",
            "description": "收集系统基础信息",
            "action_type": "auto_execution",
            "action_info": {
                "api_endpoint": "/api/v1/actions/system-info",
                "parameters": {}
            }
        },
        {
            "step_id": "step_2", 
            "description": "分析问题相关进程",
            "action_type": "manual",
            "action_info": {
                "command": "ps aux | grep -v grep",
                "expected_output": "系统进程列表"
            }
        }
    ]
    
    response = DiagnosisResponse(
        session_id=session_id,
        initial_thoughts=initial_thoughts,
        next_steps=next_steps
    )
    
    return response


@router.post("/diagnosis/sessions/{session_id}/feedback")
async def submit_feedback(session_id: str, feedback: Dict[str, Any]):
    """提交执行结果反馈"""
    
    # 模拟处理反馈
    updated_thoughts = f"基于步骤 {feedback.get('step_id', 'unknown')} 的执行结果，我建议..."
    
    next_steps = [
        {
            "step_id": "step_3",
            "description": "深入分析发现的问题",
            "action_type": "manual",
            "action_info": {
                "command": "查看相关日志文件",
                "tips": "重点关注错误信息和异常堆栈"
            }
        }
    ]
    
    return {
        "updated_thoughts": updated_thoughts,
        "next_steps": next_steps,
        "status": "in_progress"
    }


@router.get("/diagnosis/sessions/{session_id}/status")
async def get_session_status(session_id: str):
    """获取会话状态"""
    
    return {
        "session_id": session_id,
        "status": "in_progress",
        "current_step": "step_2",
        "progress_percentage": 40,
        "start_time": datetime.now().isoformat(),
        "last_update_time": datetime.now().isoformat()
    }


@router.get("/diagnosis/sessions/{session_id}/history")
async def get_session_history(session_id: str):
    """获取会话历史"""
    
    messages = [
        {
            "message_id": "msg_001",
            "type": "user_input",
            "content": "服务器CPU使用率过高",
            "timestamp": datetime.now().isoformat()
        },
        {
            "message_id": "msg_002", 
            "type": "system_response",
            "content": {
                "thoughts": "正在分析CPU使用率过高的问题...",
                "steps": []
            },
            "timestamp": datetime.now().isoformat()
        }
    ]
    
    return {
        "session_id": session_id,
        "messages": messages
    }


@router.get("/diagnosis/sessions")
async def list_sessions(user_id: Optional[str] = None, status: Optional[str] = None, 
                       page: int = 1, size: int = 20):
    """获取会话列表"""
    
    # 模拟会话列表
    sessions = [
        {
            "session_id": "session_123456",
            "problem_summary": "服务器CPU使用率过高",
            "status": "in_progress",
            "created_at": datetime.now().isoformat(),
            "last_activity": datetime.now().isoformat()
        }
    ]
    
    return {
        "sessions": sessions,
        "total_count": 1,
        "page": page,
        "size": size
    }