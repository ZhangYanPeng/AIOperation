"""
诊断API - 简化版本
"""
from typing import Optional
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

router = APIRouter()

class DiagnosisSessionCreate(BaseModel):
    problem_description: str
    initial_context: Optional[dict] = None

class DiagnosisSessionResponse(BaseModel):
    id: str
    problem_description: str
    status: str
    created_at: str
    updated_at: str

class SessionListResponse(BaseModel):
    sessions: list
    total: int
    page: int
    size: int

@router.get("/sessions", response_model=SessionListResponse)
async def get_diagnosis_sessions(
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(20, ge=1, le=100, description="每页大小"),
    status: Optional[str] = Query(None, description="会话状态筛选")
):
    """获取诊断会话列表 - 简化版"""
    return SessionListResponse(
        sessions=[],
        total=0,
        page=page,
        size=size
    )

@router.post("/sessions", response_model=DiagnosisSessionResponse)
async def create_diagnosis_session(
    session_data: DiagnosisSessionCreate
):
    """创建新的诊断会话 - 简化版"""
    import uuid
    session_id = str(uuid.uuid4())
    
    return DiagnosisSessionResponse(
        id=session_id,
        problem_description=session_data.problem_description,
        status="active",
        created_at="2024-01-01T00:00:00Z",
        updated_at="2024-01-01T00:00:00Z"
    )

@router.get("/sessions/{session_id}")
async def get_diagnosis_session(session_id: str):
    """获取诊断会话详情 - 简化版"""
    return {
        "id": session_id,
        "problem_description": "测试问题",
        "status": "completed",
        "created_at": "2024-01-01T00:00:00Z",
        "updated_at": "2024-01-01T00:00:00Z"
    }
