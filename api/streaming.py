from fastapi import APIRouter
from fastapi.responses import StreamingResponse
import asyncio
import json
from datetime import datetime

router = APIRouter()


@router.post("/diagnosis/sessions/{session_id}/stream")
async def stream_diagnosis(session_id: str):
    """流式诊断接口"""
    
    async def generate_stream():
        """生成流式响应"""
        
        # 发送思考状态
        yield f"event: thinking\n"
        yield f"data: {json.dumps({'status': 'analyzing', 'message': '正在分析问题...', 'model': 'qwen2:7b'})}\n\n"
        
        await asyncio.sleep(1)
        
        # 模拟流式 token 输出
        response_text = "根据您提供的信息，我分析这可能是由于以下几个原因导致的：1. 进程占用CPU过高 2. 系统负载过大 3. 内存不足导致频繁交换"
        
        for i, char in enumerate(response_text):
            yield f"event: token\n"
            yield f"data: {json.dumps({'content': char, 'index': i, 'model': 'qwen2:7b'})}\n\n"
            await asyncio.sleep(0.05)  # 模拟打字效果
        
        await asyncio.sleep(0.5)
        
        # 发送执行计划
        action_plan = {
            "type": "action_plan",
            "analysis": "CPU使用率过高的问题需要系统性排查",
            "next_steps": [
                {
                    "step_id": "step_2",
                    "description": "检查系统进程CPU使用情况",
                    "action_type": "manual",
                    "command": "top -n 1 -b | head -20",
                    "tips": "查看占用CPU最高的进程"
                },
                {
                    "step_id": "step_3",
                    "description": "检查系统负载",
                    "action_type": "auto_execution",
                    "api_endpoint": "/api/v1/actions/system-load"
                }
            ]
        }
        
        yield f"event: action_plan\n"
        yield f"data: {json.dumps(action_plan)}\n\n"
        
        # 完成标记
        yield f"event: complete\n"
        yield f"data: {json.dumps({'type': 'complete', 'message_id': f'msg_{session_id}', 'timestamp': datetime.now().isoformat()})}\n\n"
    
    return StreamingResponse(
        generate_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Access-Control-Allow-Origin": "*",
            "X-Accel-Buffering": "no"  # 禁用 Nginx 缓冲
        }
    )


@router.post("/diagnosis/sessions/{session_id}/interrupt")
async def interrupt_generation(session_id: str):
    """中断生成"""
    
    return {
        "status": "interrupted",
        "session_id": session_id,
        "message": "生成已中断",
        "timestamp": datetime.now().isoformat()
    }