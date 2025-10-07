"""
测试流式日志实时性的独立端点
用于验证日志输出是否被缓冲
"""
import asyncio
import sys
from fastapi import APIRouter, Response
from fastapi.responses import StreamingResponse
from app.core.logging import get_logger

router = APIRouter()
logger = get_logger(__name__)

@router.get("/test/stream-logs")
async def test_stream_logs():
    """测试流式日志的实时性"""
    
    async def generate_test_stream():
        """生成测试流式响应，观察日志输出时机"""
        
        logger.info("🚀 开始流式日志测试")
        sys.stdout.flush()  # 强制刷新
        
        for i in range(10):
            # 模拟每个token的处理
            token = f"token_{i+1}"
            
            # 立即记录日志
            logger.info(f"📝 生成第{i+1}个token: {token}")
            sys.stdout.flush()  # 强制刷新日志输出
            
            # 发送SSE数据
            data = f"data: {{\"type\": \"token\", \"token\": \"{token}\", \"index\": {i+1}}}\n\n"
            yield data
            
            # 强制交出控制权
            await asyncio.sleep(0)
            
            # 添加延迟以便观察实时性
            await asyncio.sleep(0.5)
        
        logger.info("✅ 流式日志测试完成")
        sys.stdout.flush()
        
        yield "data: {\"type\": \"complete\"}\n\n"
    
    return StreamingResponse(
        generate_test_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Access-Control-Allow-Origin": "*",
            "X-Accel-Buffering": "no"  # 禁用Nginx缓冲
        }
    )

@router.get("/test/simple-logs")
async def test_simple_logs():
    """测试简单的日志输出"""
    
    logger.info("🔍 开始简单日志测试")
    sys.stdout.flush()
    
    for i in range(5):
        logger.info(f"📋 日志消息 #{i+1}")
        sys.stdout.flush()
        await asyncio.sleep(0.2)
    
    logger.info("✅ 简单日志测试完成")
    sys.stdout.flush()
    
    return {"message": "日志测试完成，请查看后端控制台输出时机"}