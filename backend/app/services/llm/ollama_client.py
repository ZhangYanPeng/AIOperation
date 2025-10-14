"""
Ollama大模型客户端
"""
import json
import asyncio
import sys
from typing import Dict, List, Optional, AsyncGenerator, Any
import httpx
from app.core.config import settings
from app.core.logging import get_logger
from app.services.cache.decorators import cache_result

logger = get_logger(__name__)

# 导入基于requests的流式客户端
try:
    from app.services.llm.streaming_client import get_requests_ollama_client, RequestsOllamaClient
    REQUESTS_CLIENT_AVAILABLE = True
except ImportError:
    REQUESTS_CLIENT_AVAILABLE = False
    logger.warning("Requests streaming client not available, falling back to httpx")
    get_requests_ollama_client = None
    RequestsOllamaClient = None


class OllamaClient:
    """Ollama客户端"""
    
    def __init__(self, base_url: Optional[str] = None, timeout: Optional[int] = None, use_requests: bool = True):
        self.base_url = base_url or settings.ollama.base_url
        self.timeout = timeout or settings.ollama.timeout
        self.read_timeout = getattr(settings.ollama, 'read_timeout', 600)
        self.connect_timeout = getattr(settings.ollama, 'connect_timeout', 30)
        self.default_model = settings.ollama.default_model
        self.max_retries = settings.ollama.max_retries
        self.use_requests = use_requests and REQUESTS_CLIENT_AVAILABLE
        
        # 确保始终初始化 httpx 客户端，即使在 requests 模式下也作为备用
        self.client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=httpx.Timeout(
                timeout=self.timeout,
                read=self.read_timeout,
                connect=self.connect_timeout
            ),
            limits=httpx.Limits(
                max_connections=getattr(settings.ollama, 'max_connections', 20),
                max_keepalive_connections=getattr(settings.ollama, 'max_keepalive_connections', 10)
            )
        )
        
        if self.use_requests:
            logger.info("Using requests-based streaming client for Ollama")
            self.requests_client = None  # 延迟初始化，类型为 RequestsOllamaClient 或 None
        else:
            logger.info("Using httpx-based client for Ollama")
            self.requests_client = None
    
    async def __aenter__(self):
        # 连接预热，提高首次请求性能
        try:
            if self.use_requests and get_requests_ollama_client:
                self.requests_client = await get_requests_ollama_client()
            await self.health_check()
            logger.info("Ollama client connection pre-warmed successfully")
        except Exception as e:
            logger.warning(f"Failed to pre-warm Ollama connection: {e}")
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()
    
    async def close(self):
        """关闭客户端"""
        if self.use_requests and self.requests_client:
            await self.requests_client.close()
        if self.client:  # 始终关闭 httpx 客户端
            await self.client.aclose()
    
    async def health_check(self) -> bool:
        """健康检查"""
        try:
            if self.use_requests and self.requests_client:
                return await self.requests_client.health_check()
            elif self.client:  # 始终优先使用 httpx 客户端作为备用
                response = await self.client.get("/api/tags", timeout=5.0)
                return response.status_code == 200
            else:
                logger.warning("No valid client available for health check")
                return False
        except Exception as e:
            logger.error("Ollama health check failed", error=str(e), base_url=self.base_url)
            return False
    
    async def list_models(self) -> List[Dict[str, Any]]:
        """获取可用模型列表"""
        try:
            response = await self.client.get("/api/tags")
            response.raise_for_status()
            data = response.json()
            return data.get("models", [])
        except Exception as e:
            logger.error("Failed to list models", error=str(e))
            return []
    
    async def pull_model(self, model_name: str) -> bool:
        """拉取模型"""
        try:
            payload = {"name": model_name}
            response = await self.client.post("/api/pull", json=payload)
            response.raise_for_status()
            
            # 流式响应处理模型下载进度
            async for line in response.aiter_lines():
                if line:
                    try:
                        data = json.loads(line)
                        if data.get("status") == "success":
                            logger.info("Model pulled successfully", model=model_name)
                            return True
                    except json.JSONDecodeError:
                        continue
            
            return False
        except Exception as e:
            logger.error("Failed to pull model", model=model_name, error=str(e))
            return False
    
    async def generate(
        self,
        prompt: str,
        model: Optional[str] = None,
        system: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        stream: bool = False,
        **kwargs
    ) -> Dict[str, Any]:
        """生成文本"""
        model = model or self.default_model
        
        payload = {
            "model": model,
            "prompt": prompt,
            "stream": stream,
            "options": {
                "temperature": temperature,
                **({"num_predict": max_tokens} if max_tokens else {}),
                **kwargs
            }
        }
        
        if system:
            payload["system"] = system
        
        try:
            # 确保客户端可用
            if not self.client:
                raise Exception(f"Ollama客户端未初始化")
                
            response = await self.client.post("/api/generate", json=payload)
            response.raise_for_status()
            
            if stream:
                if self.use_requests and self.requests_client:
                    # 使用requests流式客户端
                    return {"response": self._stream_response_requests(
                        prompt=prompt,
                        model=model,
                        system=system,
                        temperature=temperature,
                        max_tokens=max_tokens,
                        **kwargs
                    )}
                else:
                    # 使用httpx流式响应
                    if not self.client:
                        raise Exception("httpx client not available")
                    stream_response = await self.client.post("/api/generate", json=payload)
                    stream_response.raise_for_status()
                    return {"response": self._stream_response(stream_response)}
            else:
                data = response.json()
                return {
                    "response": data.get("response", ""),
                    "model": model,
                    "total_duration": data.get("total_duration", 0),
                    "load_duration": data.get("load_duration", 0),
                    "prompt_eval_count": data.get("prompt_eval_count", 0),
                    "eval_count": data.get("eval_count", 0)
                }
        
        except Exception as e:
            error_msg = str(e)
            logger.error("Generation failed", model=model, error=error_msg)
            
            # 提供更详细的错误信息
            if "timeout" in error_msg.lower():
                raise Exception(f"Ollama连接失败: 请求超时，模型可能正在加载中，请稍后重试")
            elif "502" in error_msg or "bad gateway" in error_msg.lower():
                raise Exception(f"Ollama连接失败: 服务器网关错误(502)，可能是超时或服务重启中")
            elif "connection" in error_msg.lower():
                raise Exception(f"Ollama连接失败: 无法连接到Ollama服务({self.base_url})")
            elif "404" in error_msg:
                raise Exception(f"Ollama连接失败: 模型'{model}'不存在")
            elif "500" in error_msg:
                raise Exception(f"Ollama连接失败: 服务器内部错误")
            else:
                raise Exception(f"Ollama连接失败: {error_msg}")
    
    async def _stream_response_requests(self,
                                       prompt: str,
                                       model: str,
                                       system: Optional[str] = None,
                                       temperature: float = 0.7,
                                       max_tokens: Optional[int] = None,
                                       **kwargs) -> AsyncGenerator[str, None]:
        """使用requests客户端进行流式响应"""
        try:
            print("🔥 OLLAMA: Starting requests stream response processing")
            sys.stdout.flush()
            logger.info("Starting requests-based stream generation")
            
            if not self.requests_client:
                raise Exception("Requests client not available")
            
            chunk_count = 0
            async for chunk in self.requests_client.stream_generate(
                prompt=prompt,
                model=model,
                system=system,
                temperature=temperature,
                max_tokens=max_tokens,
                **kwargs
            ):
                chunk_count += 1
                print(f"🔥 OLLAMA: Yielding requests chunk {chunk_count}: '{chunk[:10]}...'")
                sys.stdout.flush()
                logger.debug(f"Ollama yielding requests chunk {chunk_count}: '{chunk[:10]}...'")
                yield chunk
                await asyncio.sleep(0)  # 强制交出控制权
                
            print(f"🔥 OLLAMA: requests Stream completed, total chunks: {chunk_count}")
            sys.stdout.flush()
            logger.info(f"requests Stream completed, total chunks: {chunk_count}")
            
        except Exception as e:
            print(f"🔥 OLLAMA: requests Stream error: {str(e)}")
            sys.stdout.flush()
            logger.error(f"requests Stream error: {str(e)}")
            raise Exception(f"StreamError: requests流式响应错误 - {str(e)}")
    
    async def _stream_response(self, response: httpx.Response) -> AsyncGenerator[str, None]:
        """处理httpx流式响应 - 优化版本，解决缓冲延迟问题"""
        try:
            print("🔥 OLLAMA: Starting httpx stream response processing")
            sys.stdout.flush()
            logger.debug("Starting httpx stream response processing")
            
            line_count = 0
            chunk_count = 0
            buffer = ""
            
            # 使用更激进的流式读取策略，减少缓冲器大小以降低延迟
            try:
                async for raw_chunk in response.aiter_bytes(chunk_size=512):  # 减小缓冲器以降低延迟
                    if raw_chunk:
                        # 转换为字符串并添加到缓冲区
                        chunk_str = raw_chunk.decode('utf-8', errors='ignore')
                        buffer += chunk_str
                        
                        # 处理缓冲区中的完整行
                        while '\n' in buffer:
                            line, buffer = buffer.split('\n', 1)
                            line = line.strip()
                            
                            if line:
                                line_count += 1
                                try:
                                    data = json.loads(line)
                                    if "response" in data:
                                        chunk = data["response"]
                                        if chunk:  # 只返回非空内容
                                            chunk_count += 1
                                            print(f"🔥 OLLAMA: Yielding httpx chunk {chunk_count}: '{chunk[:10]}...'")
                                            sys.stdout.flush()
                                            sys.stderr.flush()
                                            
                                            logger.debug(f"Ollama yielding httpx chunk {chunk_count}: '{chunk[:10]}...'")
                                            # 强制刷新日志输出
                                            sys.stdout.flush()
                                            yield chunk
                                            
                                            # 强制交出控制权，确保立即发送，优化性能
                                            await asyncio.sleep(0.001)  # 微小延迟，优化性能
                                            
                                    if data.get("done", False):
                                        print(f"🔥 OLLAMA: httpx Stream completed with done flag, total chunks: {chunk_count}")
                                        sys.stdout.flush()
                                        logger.debug(f"httpx Stream completed with done flag, total chunks: {chunk_count}")
                                        return
                                except json.JSONDecodeError as e:
                                    logger.warning(f"JSON decode error on line {line_count}: {e}")
                                    continue
            except asyncio.TimeoutError:
                logger.error("httpx Stream response timeout")
                raise Exception("ReadTimeout: httpx流式响应读取超时")
            except Exception as e:
                logger.error(f"httpx Stream response read error: {e}")
                raise Exception(f"ReadTimeout: {str(e)}")
            
            # 处理最后的缓冲区内容（如果有）
            if buffer.strip():
                try:
                    data = json.loads(buffer.strip())
                    if "response" in data:
                        chunk = data["response"]
                        if chunk:
                            chunk_count += 1
                            print(f"🔥 OLLAMA: Final httpx chunk {chunk_count}: '{chunk[:10]}...'")
                            sys.stdout.flush()
                            yield chunk
                except json.JSONDecodeError:
                    pass
            
            print(f"🔥 OLLAMA: httpx Stream processing completed, total lines: {line_count}, chunks: {chunk_count}")
            sys.stdout.flush()
            logger.debug(f"httpx Stream processing completed, total lines: {line_count}, chunks: {chunk_count}")
            
        except Exception as e:
            print(f"🔥 OLLAMA: httpx Stream response error: {str(e)}")
            sys.stdout.flush()
            logger.error("httpx Stream response error", error=str(e))
            # 重新抛出更明确的错误信息
            if "timeout" in str(e).lower() or "ReadTimeout" in str(e):
                raise Exception(f"ReadTimeout: Ollama httpx流式响应超时 - {str(e)}")
            else:
                raise Exception(f"ReadTimeout: Ollama httpx流式响应错误 - {str(e)}")
    
    async def chat(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        stream: bool = False,
        **kwargs
    ) -> Dict[str, Any]:
        """对话生成"""
        model = model or self.default_model
        
        payload = {
            "model": model,
            "messages": messages,
            "stream": stream,
            "options": {
                "temperature": temperature,
                **({"num_predict": max_tokens} if max_tokens else {}),
                **kwargs
            }
        }
        
        try:
            # 确保客户端可用
            if not self.client:
                raise Exception(f"Ollama客户端未初始化")
                
            response = await self.client.post("/api/chat", json=payload)
            response.raise_for_status()
            
            if stream:
                return {"response": self._stream_chat_response(response)}
            else:
                data = response.json()
                return {
                    "message": data.get("message", {}),
                    "model": model,
                    "total_duration": data.get("total_duration", 0),
                    "prompt_eval_count": data.get("prompt_eval_count", 0),
                    "eval_count": data.get("eval_count", 0)
                }
        
        except Exception as e:
            logger.error("Chat failed", model=model, error=str(e))
            raise
    
    async def _stream_chat_response(self, response: httpx.Response) -> AsyncGenerator[Dict[str, Any], None]:
        """处理流式对话响应"""
        try:
            async for line in response.aiter_lines():
                if line:
                    try:
                        data = json.loads(line)
                        if "message" in data:
                            yield data["message"]
                        if data.get("done", False):
                            break
                    except json.JSONDecodeError:
                        continue
        except Exception as e:
            logger.error("Stream chat response error", error=str(e))
    
    async def embeddings(
        self,
        prompt: str,
        model: Optional[str] = None
    ) -> List[float]:
        """生成嵌入向量"""
        model = model or "all-minilm"  # 默认嵌入模型
        
        payload = {
            "model": model,
            "prompt": prompt
        }
        
        try:
            # 确保客户端可用
            if not self.client:
                raise Exception(f"Ollama客户端未初始化")
                
            response = await self.client.post("/api/embeddings", json=payload)
            response.raise_for_status()
            data = response.json()
            return data.get("embedding", [])
        
        except Exception as e:
            logger.error("Embeddings failed", model=model, error=str(e))
            return []
    
    async def generate_with_retry(self, *args, **kwargs) -> Dict[str, Any]:
        """带重试的生成"""
        last_exception = None
        
        for attempt in range(self.max_retries):
            try:
                return await self.generate(*args, **kwargs)
            except Exception as e:
                last_exception = e
                logger.warning(
                    "Generation attempt failed",
                    attempt=attempt + 1,
                    max_retries=self.max_retries,
                    error=str(e)
                )
                
                if attempt < self.max_retries - 1:
                    # 指数退避，但减少重试间隔
                    await asyncio.sleep(1.5 ** attempt)  # 更快的重试策略
        
        # 所有重试都失败
        logger.error("All generation attempts failed", error=str(last_exception))
        if last_exception:
            raise last_exception
        else:
            raise Exception("All generation attempts failed with unknown error")


# 全局Ollama客户端实例
_ollama_client: Optional[OllamaClient] = None


async def get_ollama_client(use_requests: bool = True) -> OllamaClient:
    """获取Ollama客户端实例"""
    global _ollama_client
    if _ollama_client is None:
        _ollama_client = OllamaClient(use_requests=use_requests)
    return _ollama_client


async def close_ollama_client():
    """关闭Ollama客户端"""
    global _ollama_client
    if _ollama_client:
        await _ollama_client.close()
        _ollama_client = None