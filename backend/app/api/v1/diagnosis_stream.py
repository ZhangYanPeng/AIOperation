"""
诊断流式API - 整合8000端口的流式对话功能
"""
import json
import asyncio
from typing import Dict, Any, Optional
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.database import get_session, User, DiagnosisSession
from app.middleware.auth import get_current_user
from app.services.diagnosis.diagnosis_engine import KnowledgeDrivenDiagnosisEngine
from app.services.llm.ollama_client import OllamaClient
from app.services.knowledge.knowledge_base_client import KnowledgeBaseClient
from app.core.logging import get_logger

router = APIRouter()
logger = get_logger(__name__)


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
    session_data: DiagnosisSessionCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session)
):
    """
    创建诊断会话
    
    整合了8000端口的会话创建功能
    """
    try:
        # 创建数据库会话记录
        diagnosis_session = DiagnosisSession(
            user_id=current_user.id,
            problem_description=session_data.problem_description,
            initial_context=session_data.initial_context or {},
            status="active"
        )
        
        db.add(diagnosis_session)
        await db.commit()
        await db.refresh(diagnosis_session)
        
        logger.info(f"诊断会话创建成功: session_id={diagnosis_session.id}, user={current_user.username}")
        
        return {
            "id": str(diagnosis_session.id),
            "title": session_data.problem_description[:50] + ("..." if len(session_data.problem_description) > 50 else ""),
            "problem_description": diagnosis_session.problem_description,
            "status": diagnosis_session.status,
            "created_at": diagnosis_session.created_at.isoformat(),
            "updated_at": diagnosis_session.updated_at.isoformat()
        }
        
    except Exception as e:
        logger.error(f"创建诊断会话失败: {e}", exc_info=True)
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"创建会话失败: {str(e)}")


@router.post("/sessions/{session_id}/stream-chat")
async def stream_chat(
    session_id: str,
    chat_request: StreamChatRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session)
):
    """
    流式对话API
    
    整合了8000端口的流式诊断对话功能,结合新的知识库驱动架构
    """
    try:
        # 验证会话存在且属于当前用户
        session = await db.get(DiagnosisSession, session_id)
        if not session:
            raise HTTPException(status_code=404, detail="会话不存在")
        
        if str(session.user_id) != str(current_user.id):
            raise HTTPException(status_code=403, detail="无权访问此会话")
        
        # 创建流式响应生成器
        async def generate_stream():
            """生成流式响应"""
            try:
                # 1. 发送开始标记
                yield f"data: {json.dumps({'type': 'start', 'message': '开始智能诊断...'}, ensure_ascii=False)}\n\n"
                await asyncio.sleep(0.1)
                
                # 2. 初始化诊断引擎
                kb_client = KnowledgeBaseClient()
                ollama_client = OllamaClient()
                
                diagnosis_engine = KnowledgeDrivenDiagnosisEngine(
                    knowledge_base_client=kb_client,
                    ollama_client=ollama_client
                )
                
                # 3. 解析用户输入,提取诊断类型和参数
                yield f"data: {json.dumps({'type': 'step', 'message': '正在分析问题描述...'}, ensure_ascii=False)}\n\n"
                
                # 使用Ollama理解用户输入
                understanding = await ollama_client.generate(
                    model="qwen2:7b",
                    prompt=f"""
分析以下问题描述,提取诊断类型和关键参数。

问题描述: {chat_request.message}

请以JSON格式输出:
{{
    "diagnosis_type": "诊断类型(如website_access)",
    "parameters": {{"参数名": "参数值"}},
    "summary": "问题简要描述"
}}

支持的诊断类型:
- website_access: 网站访问故障
- network_connectivity: 网络连通性问题
- service_health: 服务健康检查
""",
                    temperature=0.1,
                    format="json"
                )
                
                understanding_result = json.loads(understanding.get("response", "{}"))
                diagnosis_type = understanding_result.get("diagnosis_type", "website_access")
                parameters = understanding_result.get("parameters", {})
                
                yield f"data: {json.dumps({'type': 'analysis', 'data': understanding_result}, ensure_ascii=False)}\n\n"
                
                # 4. 执行知识库驱动的诊断
                yield f"data: {json.dumps({'type': 'step', 'message': '正在执行智能诊断流程...'}, ensure_ascii=False)}\n\n"
                
                diagnosis_result = await diagnosis_engine.diagnose(
                    diagnosis_type=diagnosis_type,
                    user_input=parameters,
                    session_id=session_id
                )
                
                # 5. 流式输出诊断步骤
                for step_index, step in enumerate(diagnosis_result.get("steps", [])):
                    step_data = {
                        "type": "diagnosis_step",
                        "step_index": step_index + 1,
                        "step_name": step.get("step_name"),
                        "summary": step.get("parsed_result", {}).get("summary", ""),
                        "status": step.get("parsed_result", {}).get("status", "")
                    }
                    yield f"data: {json.dumps(step_data, ensure_ascii=False)}\n\n"
                    await asyncio.sleep(0.2)  # 模拟流式输出
                
                # 6. 输出诊断结论
                yield f"data: {json.dumps({'type': 'conclusion', 'message': diagnosis_result.get('conclusion')}, ensure_ascii=False)}\n\n"
                
                # 7. 输出诊断路径
                path_data = {
                    "type": "diagnosis_path",
                    "path": diagnosis_result.get("diagnosis_path", []),
                    "total_steps": diagnosis_result.get("total_steps", 0)
                }
                yield f"data: {json.dumps(path_data, ensure_ascii=False)}\n\n"
                
                # 8. 更新会话状态
                session.status = "completed"
                session.diagnosis_result = diagnosis_result
                await db.commit()
                
                # 9. 发送完成标记
                yield f"data: {json.dumps({'type': 'end', 'message': '诊断完成'}, ensure_ascii=False)}\n\n"
                
                # 关闭资源
                await diagnosis_engine.close()
                
            except Exception as e:
                logger.error(f"流式诊断失败: {e}", exc_info=True)
                error_data = {
                    "type": "error",
                    "message": f"诊断过程出错: {str(e)}"
                }
                yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n"
        
        # 返回流式响应
        return StreamingResponse(
            generate_stream(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no"
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"流式对话API失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"对话失败: {str(e)}")


@router.get("/sessions/{session_id}")
async def get_diagnosis_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session)
):
    """获取诊断会话详情"""
    session = await db.get(DiagnosisSession, session_id)
    
    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")
    
    if str(session.user_id) != str(current_user.id):
        raise HTTPException(status_code=403, detail="无权访问此会话")
    
    return {
        "id": str(session.id),
        "problem_description": session.problem_description,
        "status": session.status,
        "diagnosis_result": session.diagnosis_result,
        "created_at": session.created_at.isoformat(),
        "updated_at": session.updated_at.isoformat()
    }
