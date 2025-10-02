"""
命令执行器 - 负责实际执行系统命令
"""

import asyncio
import os
import signal
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
import subprocess
import shlex

from app.core.config import settings
from app.services.execution.execution_models import ExecutionResult, ExecutionStatus

logger = logging.getLogger(__name__)


class CommandExecutor:
    """命令执行器"""
    
    def __init__(self):
        self.allowed_commands = settings.execution.allowed_commands
        self.timeout = settings.execution.timeout
        self.max_concurrent = settings.execution.max_concurrent_executions
        self._running_processes: Dict[str, asyncio.subprocess.Process] = {}
    
    async def execute(
        self,
        command: str,
        environment: Dict[str, Any] = None,
        timeout: int = None,
        user_id: str = None,
        session_id: str = None
    ) -> ExecutionResult:
        """执行单个命令"""
        
        result = ExecutionResult(
            command=command,
            environment=environment or {},
            timeout=timeout or self.timeout,
            user_id=user_id,
            session_id=session_id
        )
        
        try:
            if not self._is_command_allowed(command):
                result.mark_failed(f"Command not allowed: {command}")
                return result
            
            if len(self._running_processes) >= self.max_concurrent:
                result.mark_failed("Maximum concurrent executions reached")
                return result
            
            logger.info(f"Executing command: {command}")
            result.mark_started()
            
            env = os.environ.copy()
            if environment:
                env.update({k: str(v) for k, v in environment.items()})
            
            try:
                cmd_args = shlex.split(command)
            except ValueError as e:
                result.mark_failed(f"Invalid command syntax: {e}")
                return result
            
            process = await asyncio.create_subprocess_exec(
                *cmd_args,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env=env,
                cwd=os.getcwd(),
                preexec_fn=os.setsid if os.name != 'nt' else None
            )
            
            self._running_processes[result.execution_id] = process
            
            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(),
                    timeout=result.timeout
                )
                
                output = stdout.decode('utf-8', errors='replace') if stdout else ""
                error = stderr.decode('utf-8', errors='replace') if stderr else ""
                
                combined_output = output
                if error:
                    combined_output += f"\n[STDERR]\n{error}"
                
                if process.returncode == 0:
                    result.mark_completed(combined_output, process.returncode)
                else:
                    result.mark_failed(f"Command failed with exit code {process.returncode}\n{combined_output}", process.returncode)
                
            except asyncio.TimeoutError:
                logger.warning(f"Command timed out: {command}")
                await self._kill_process(process)
                result.mark_timeout()
                
            except Exception as e:
                logger.error(f"Execution error: {e}")
                await self._kill_process(process)
                result.mark_failed(str(e))
            
            finally:
                self._running_processes.pop(result.execution_id, None)
        
        except Exception as e:
            logger.error(f"Failed to execute command: {e}")
            result.mark_failed(str(e))
        
        return result
    
    async def execute_batch(
        self,
        commands: List[Dict[str, Any]],
        sequential: bool = True,
        stop_on_error: bool = False,
        user_id: str = None
    ) -> List[ExecutionResult]:
        """批量执行命令"""
        results = []
        
        if sequential:
            for cmd_info in commands:
                result = await self.execute(
                    command=cmd_info["command"],
                    environment=cmd_info.get("environment", {}),
                    timeout=cmd_info.get("timeout"),
                    user_id=user_id
                )
                results.append(result)
                
                if stop_on_error and not result.is_successful():
                    logger.warning(f"Stopping batch execution due to error in command: {cmd_info['command']}")
                    break
        else:
            tasks = []
            for cmd_info in commands:
                task = asyncio.create_task(
                    self.execute(
                        command=cmd_info["command"],
                        environment=cmd_info.get("environment", {}),
                        timeout=cmd_info.get("timeout"),
                        user_id=user_id
                    )
                )
                tasks.append(task)
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    error_result = ExecutionResult(
                        command=commands[i]["command"],
                        user_id=user_id
                    )
                    error_result.mark_failed(str(result))
                    results[i] = error_result
        
        return results
    
    async def stop_execution(self, execution_id: str) -> bool:
        """停止指定的执行"""
        process = self._running_processes.get(execution_id)
        if process:
            await self._kill_process(process)
            self._running_processes.pop(execution_id, None)
            logger.info(f"Stopped execution: {execution_id}")
            return True
        return False
    
    async def _kill_process(self, process: asyncio.subprocess.Process):
        """终止进程"""
        try:
            if process.returncode is None:
                if os.name != 'nt':
                    os.killpg(os.getpgid(process.pid), signal.SIGTERM)
                    try:
                        await asyncio.wait_for(process.wait(), timeout=5.0)
                    except asyncio.TimeoutError:
                        os.killpg(os.getpgid(process.pid), signal.SIGKILL)
                else:
                    process.terminate()
                    try:
                        await asyncio.wait_for(process.wait(), timeout=5.0)
                    except asyncio.TimeoutError:
                        process.kill()
        except (ProcessLookupError, PermissionError) as e:
            logger.debug(f"Process already terminated: {e}")
        except Exception as e:
            logger.error(f"Error killing process: {e}")
    
    def _is_command_allowed(self, command: str) -> bool:
        """检查命令是否被允许"""
        if not self.allowed_commands:
            return True
        
        try:
            cmd_parts = shlex.split(command)
            if not cmd_parts:
                return False
            
            base_command = cmd_parts[0]
            
            for allowed in self.allowed_commands:
                if base_command == allowed or command.startswith(allowed):
                    return True
                    
            return False
            
        except ValueError:
            return False
    
    def get_running_executions(self) -> Dict[str, Dict[str, Any]]:
        """获取正在运行的执行"""
        running = {}
        for execution_id, process in self._running_processes.items():
            running[execution_id] = {
                "pid": process.pid,
                "returncode": process.returncode,
                "started_at": datetime.now().isoformat()
            }
        return running
    
    async def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        return {
            "status": "healthy",
            "running_executions": len(self._running_processes),
            "max_concurrent": self.max_concurrent,
            "allowed_commands": len(self.allowed_commands) if self.allowed_commands else "unlimited",
            "default_timeout": self.timeout
        }


command_executor = CommandExecutor()


async def get_command_executor() -> CommandExecutor:
    """获取命令执行器实例"""
    return command_executor