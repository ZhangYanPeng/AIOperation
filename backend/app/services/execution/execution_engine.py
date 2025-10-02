"""
执行引擎主服务
"""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta

from app.services.execution.command_executor import get_command_executor, CommandExecutor
from app.services.execution.execution_models import ExecutionResult, ExecutionStatus, ExecutionStats
from app.services.cache.redis_client import get_redis_client

logger = logging.getLogger(__name__)


class ExecutionEngine:
    """执行引擎主服务"""
    
    def __init__(self):
        self.executor: Optional[CommandExecutor] = None
        self.redis_client = None
        self._execution_history: Dict[str, ExecutionResult] = {}
        self._stats = ExecutionStats()
    
    async def initialize(self):
        """初始化执行引擎"""
        self.executor = await get_command_executor()
        self.redis_client = await get_redis_client()
        logger.info("Execution engine initialized")
    
    async def execute_command(
        self,
        command: str,
        environment: Dict[str, Any] = None,
        timeout: int = None,
        user_id: str = None,
        session_id: str = None
    ) -> ExecutionResult:
        """执行单个命令"""
        if not self.executor:
            await self.initialize()
        
        try:
            # 执行命令
            result = await self.executor.execute(
                command=command,
                environment=environment,
                timeout=timeout,
                user_id=user_id,
                session_id=session_id
            )
            
            # 保存执行结果
            await self._save_execution_result(result)
            
            # 更新统计信息
            self._update_stats(result)
            
            return result
            
        except Exception as e:
            logger.error(f"Command execution failed: {e}")
            # 创建失败结果
            result = ExecutionResult(
                command=command,
                environment=environment or {},
                timeout=timeout or 300,
                user_id=user_id,
                session_id=session_id
            )
            result.mark_failed(str(e))
            await self._save_execution_result(result)
            return result
    
    async def execute_batch(
        self,
        commands: List[Dict[str, Any]],
        sequential: bool = True,
        stop_on_error: bool = False,
        user_id: str = None
    ) -> List[ExecutionResult]:
        """批量执行命令"""
        if not self.executor:
            await self.initialize()
        
        try:
            results = await self.executor.execute_batch(
                commands=commands,
                sequential=sequential,
                stop_on_error=stop_on_error,
                user_id=user_id
            )
            
            # 保存所有执行结果
            for result in results:
                await self._save_execution_result(result)
                self._update_stats(result)
            
            return results
            
        except Exception as e:
            logger.error(f"Batch execution failed: {e}")
            return []
    
    async def get_execution_result(self, execution_id: str) -> Optional[ExecutionResult]:
        """获取执行结果"""
        try:
            # 先从内存缓存查找
            if execution_id in self._execution_history:
                return self._execution_history[execution_id]
            
            # 从Redis查找
            if self.redis_client:
                key = f"execution:{execution_id}"
                data = await self.redis_client.get(key)
                if data:
                    result = ExecutionResult.model_validate_json(data)
                    # 缓存到内存
                    self._execution_history[execution_id] = result
                    return result
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to get execution result: {e}")
            return None
    
    async def get_execution_history(
        self, 
        user_id: str = None,
        limit: int = 50,
        offset: int = 0,
        status: str = None
    ) -> List[ExecutionResult]:
        """获取执行历史"""
        try:
            history = []
            
            # 从内存缓存获取
            for result in self._execution_history.values():
                if user_id and result.user_id != user_id:
                    continue
                if status and result.status != status:
                    continue
                history.append(result)
            
            # 按时间倒序排序
            history.sort(key=lambda x: x.started_at, reverse=True)
            
            # 分页
            return history[offset:offset + limit]
            
        except Exception as e:
            logger.error(f"Failed to get execution history: {e}")
            return []
    
    async def stop_execution(self, execution_id: str) -> bool:
        """停止执行"""
        if not self.executor:
            await self.initialize()
        
        try:
            success = await self.executor.stop_execution(execution_id)
            
            if success:
                # 更新执行结果状态
                result = await self.get_execution_result(execution_id)
                if result:
                    result.mark_cancelled()
                    await self._save_execution_result(result)
            
            return success
            
        except Exception as e:
            logger.error(f"Failed to stop execution: {e}")
            return False
    
    async def get_engine_status(self) -> Dict[str, Any]:
        """获取引擎状态"""
        if not self.executor:
            await self.initialize()
        
        try:
            executor_health = await self.executor.health_check()
            running_executions = self.executor.get_running_executions()
            
            return {
                "status": "healthy",
                "executor": executor_health,
                "running_executions": running_executions,
                "stats": {
                    "total_executions": self._stats.total_executions,
                    "successful_executions": self._stats.successful_executions,
                    "failed_executions": self._stats.failed_executions,
                    "average_duration_ms": self._stats.average_duration_ms,
                    "active_executions": len(running_executions)
                },
                "memory_cache_size": len(self._execution_history)
            }
            
        except Exception as e:
            logger.error(f"Failed to get engine status: {e}")
            return {"status": "unhealthy", "error": str(e)}
    
    async def _save_execution_result(self, result: ExecutionResult):
        """保存执行结果"""
        try:
            # 保存到内存缓存
            self._execution_history[result.execution_id] = result
            
            # 保存到Redis（设置过期时间）
            if self.redis_client:
                key = f"execution:{result.execution_id}"
                await self.redis_client.setex(
                    key, 
                    3600 * 24,  # 24小时过期
                    result.model_dump_json()
                )
            
            # 清理过期的内存缓存
            await self._cleanup_memory_cache()
            
        except Exception as e:
            logger.error(f"Failed to save execution result: {e}")
    
    async def _cleanup_memory_cache(self):
        """清理内存缓存"""
        try:
            # 如果缓存过多，清理旧的记录
            if len(self._execution_history) > 1000:
                # 按时间排序，保留最新的500条
                sorted_results = sorted(
                    self._execution_history.values(),
                    key=lambda x: x.started_at,
                    reverse=True
                )
                
                # 清空并重建缓存
                self._execution_history.clear()
                for result in sorted_results[:500]:
                    self._execution_history[result.execution_id] = result
                
                logger.info("Memory cache cleaned up")
                
        except Exception as e:
            logger.error(f"Failed to cleanup memory cache: {e}")
    
    def _update_stats(self, result: ExecutionResult):
        """更新统计信息"""
        try:
            self._stats.total_executions += 1
            
            if result.is_successful():
                self._stats.successful_executions += 1
            else:
                self._stats.failed_executions += 1
            
            # 计算平均执行时间
            if result.duration_ms is not None:
                total_time = self._stats.average_duration_ms * (self._stats.total_executions - 1) + result.duration_ms
                self._stats.average_duration_ms = total_time / self._stats.total_executions
                
        except Exception as e:
            logger.error(f"Failed to update stats: {e}")


# 全局执行引擎实例
execution_engine = ExecutionEngine()


async def get_execution_engine() -> ExecutionEngine:
    """获取执行引擎实例"""
    return execution_engine