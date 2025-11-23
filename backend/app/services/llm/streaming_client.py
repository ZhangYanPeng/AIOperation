"""
基于requests的流式HTTP客户端
解决httpx流式输出兼容性问题
"""
import json
import requests
import asyncio
import threading
from typing import Dict, List, Optional, AsyncGenerator, Any, Union
from concurrent.futures import ThreadPoolExecutor
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from urllib3 import disable_warnings
from urllib3.exceptions import InsecureRequestWarning
import time

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

# 禁用SSL警告
disable_warnings(InsecureRequestWarning)


class StreamingHTTPClient:
    """基于requests的流式HTTP客户端"""
    
    def __init__(self, 
                 base_url: str,
                 timeout: int = 60,
                 read_timeout: int = 300,
                 connect_timeout: int = 30,
                 max_retries: int = 3,
                 verify_ssl: bool = False):
        self.base_url = base_url.rstrip('/')
        self.timeout = timeout
        self.read_timeout = read_timeout
        self.connect_timeout = connect_timeout
        self.max_retries = max_retries
        self.verify_ssl = verify_ssl
        
        # 线程池用于异步执行同步requests
        self._executor = ThreadPoolExecutor(max_workers=10, thread_name_prefix="stream_client")
        
        # 创建session
        self.session = self._create_session()
    
    def _create_session(self) -> requests.Session:
        """创建配置好的requests session"""
        session = requests.Session()
        
        # 配置重试策略
        retry_strategy = Retry(
            total=self.max_retries,
            connect=self.max_retries,
            read=self.max_retries,
            status_forcelist=[429, 500, 502, 503, 504],
            backoff_factor=1,
            raise_on_status=False
        )
        
        # 配置适配器
        adapter = HTTPAdapter(
            max_retries=retry_strategy,
            pool_connections=20,
            pool_maxsize=20
        )
        
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        
        # 默认headers
        session.headers.update({
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'User-Agent': 'AIOperation-StreamClient/1.0',
            'Connection': 'keep-alive'
        })
        
        return session
    
    def _stream_response_sync(self, 
                             method: str, 
                             endpoint: str, 
                             data: Optional[Dict] = None,
                             chunk_size: int = 1024) -> requests.Response:
        """同步流式请求（在线程池中执行）"""
        url = f"{self.base_url}{endpoint}"
        
        try:
            response = self.session.request(
                method=method.upper(),
                url=url,
                json=data,
                timeout=(self.connect_timeout, self.read_timeout),
                verify=self.verify_ssl,
                stream=True  # 关键：启用流式响应
            )
            
            response.raise_for_status()
            return response
            
        except requests.exceptions.Timeout as e:
            logger.error(f"Request timeout: {e}")
            raise Exception(f"Ollama连接失败: 请求超时，模型可能正在加载中，请稍后重试")
        except requests.exceptions.ConnectionError as e:
            logger.error(f"Connection error: {e}")
            raise Exception(f"Ollama连接失败: 无法连接到Ollama服务({self.base_url})")
        except requests.exceptions.RequestException as e:
            logger.error(f"Request error: {e}")
            raise Exception(f"Ollama连接失败: 请求错误 - {str(e)}")
    
    async def stream_post(self, 
                         endpoint: str, 
                         data: Optional[Dict] = None,
                         chunk_size: int = 512) -> AsyncGenerator[str, None]:
        """异步流式POST请求"""
        logger.info(f"Starting stream POST to {endpoint}")
        
        try:
            # 在线程池中执行同步requests
            response = await asyncio.get_event_loop().run_in_executor(
                self._executor,
                self._stream_response_sync,
                'POST',
                endpoint,
                data,
                chunk_size
            )
            
            logger.info(f"Stream response started, status: {response.status_code}")
            
            # 流式读取响应
            token_count = 0
            buffer = ""
            
            # 使用较小的chunk_size减少延迟
            for chunk in response.iter_content(chunk_size=chunk_size, decode_unicode=False):
                if chunk:
                    # 确保处理字节数据
                    chunk_str = chunk.decode('utf-8', errors='ignore') if isinstance(chunk, bytes) else str(chunk)
                    buffer += chunk_str
                    
                    # 按行处理数据
                    while '\n' in buffer:
                        line, buffer = buffer.split('\n', 1)
                        line = line.strip()
                        
                        if line:
                            try:
                                data = json.loads(line)
                                if "response" in data:
                                    content = data["response"]
                                    if content:  # 只返回非空内容
                                        token_count += 1
                                        logger.debug(f"Yielding token {token_count}: '{content[:10]}...'")
                                        yield content
                                        
                                        # 强制交出控制权
                                        await asyncio.sleep(0)
                                
                                if data.get("done", False):
                                    logger.info(f"Stream completed with done flag, total tokens: {token_count}")
                                    return
                                    
                            except json.JSONDecodeError as e:
                                logger.warning(f"JSON decode error: {e}, line: {line}")
                                continue
            
            # 处理最后的缓冲区内容
            if buffer.strip():
                try:
                    data = json.loads(buffer.strip())
                    if "response" in data:
                        content = data["response"]
                        if content:
                            token_count += 1
                            yield content
                except json.JSONDecodeError:
                    pass
            
            logger.info(f"Stream processing completed, total tokens: {token_count}")
            
        except Exception as e:
            logger.error(f"Stream error: {str(e)}")
            # 提供更友好的错误消息
            error_msg = str(e)
            if "timeout" in error_msg.lower():
                raise Exception(f"Ollama连接失败: 响应超时，模型可能正在加载中")
            elif "connection" in error_msg.lower():
                raise Exception(f"Ollama连接失败: 网络连接错误")
            else:
                raise Exception(f"Ollama连接失败: {error_msg}")
        finally:
            # 确保响应被关闭
            if 'response' in locals():
                response.close()
    
    async def stream_generate(self,
                             prompt: str,
                             model: str = "qwen2:7b",
                             system: Optional[str] = None,
                             temperature: float = 0.7,
                             max_tokens: Optional[int] = None,
                             **kwargs) -> AsyncGenerator[str, None]:
        """流式生成文本"""
        payload = {
            "model": model,
            "prompt": prompt,
            "stream": True,
            "options": {
                "temperature": temperature,
                **({"num_predict": max_tokens} if max_tokens else {}),
                **kwargs
            }
        }
        
        if system:
            payload["system"] = system
        
        logger.info(f"Starting stream generation with model: {model}")
        
        async for chunk in self.stream_post("/api/generate", payload):
            yield chunk
    
    async def stream_chat(self,
                         messages: List[Dict[str, str]],
                         model: str = "qwen2:7b",
                         temperature: float = 0.7,
                         max_tokens: Optional[int] = None,
                         **kwargs) -> AsyncGenerator[str, None]:
        """流式对话"""
        payload = {
            "model": model,
            "messages": messages,
            "stream": True,
            "options": {
                "temperature": temperature,
                **({"num_predict": max_tokens} if max_tokens else {}),
                **kwargs
            }
        }
        
        logger.info(f"Starting stream chat with model: {model}")
        
        # 对于chat接口，需要处理不同的响应格式
        async for response in self.stream_post("/api/chat", payload):
            # chat接口返回的是消息格式，这里简化处理
            yield response
    
    async def health_check(self) -> bool:
        """健康检查"""
        try:
            response = await asyncio.get_event_loop().run_in_executor(
                self._executor,
                lambda: self.session.get(f"{self.base_url}/api/tags", timeout=5)
            )
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return False
    
    def close(self):
        """关闭客户端"""
        if hasattr(self, 'session'):
            self.session.close()
        if hasattr(self, '_executor'):
            self._executor.shutdown(wait=True)
        logger.info("Streaming HTTP client closed")
    
    def __del__(self):
        """析构函数"""
        try:
            self.close()
        except:
            pass


class RequestsOllamaClient:
    """基于requests的Ollama客户端"""
    
    def __init__(self, base_url: Optional[str] = None, timeout: Optional[int] = None):
        self.base_url = base_url or 'http://localhost:11434'
        self.timeout = timeout or 60
        self.read_timeout = 300
        self.connect_timeout = 30
        self.default_model = 'qwen2:7b'
        self.max_retries = 3
        
        # 创建流式客户端
        self.client = StreamingHTTPClient(
            base_url=self.base_url,
            timeout=self.timeout,
            read_timeout=self.read_timeout,
            connect_timeout=self.connect_timeout,
            max_retries=self.max_retries
        )
    
    async def stream_generate(self,
                             prompt: str,
                             model: Optional[str] = None,
                             system: Optional[str] = None,
                             temperature: float = 0.7,
                             max_tokens: Optional[int] = None,
                             **kwargs) -> AsyncGenerator[str, None]:
        """流式生成"""
        model = model or self.default_model
        
        logger.info(f"Starting requests-based stream generation with model: {model}")
        
        try:
            async for chunk in self.client.stream_generate(
                prompt=prompt,
                model=model,
                system=system,
                temperature=temperature,
                max_tokens=max_tokens,
                **kwargs
            ):
                yield chunk
                
        except Exception as e:
            logger.error(f"Requests stream generate failed: {e}")
            raise
    
    async def stream_chat(self,
                         messages: List[Dict[str, str]],
                         model: Optional[str] = None,
                         temperature: float = 0.7,
                         max_tokens: Optional[int] = None,
                         **kwargs) -> AsyncGenerator[str, None]:
        """流式对话"""
        model = model or self.default_model
        
        logger.info(f"Starting requests-based stream chat with model: {model}")
        
        try:
            async for chunk in self.client.stream_chat(
                messages=messages,
                model=model,
                temperature=temperature,
                max_tokens=max_tokens,
                **kwargs
            ):
                yield chunk
                
        except Exception as e:
            logger.error(f"Requests stream chat failed: {e}")
            raise
    
    async def health_check(self) -> bool:
        """健康检查"""
        return await self.client.health_check()
    
    async def close(self):
        """关闭客户端"""
        self.client.close()


# 全局实例
_requests_ollama_client: Optional[RequestsOllamaClient] = None


async def get_requests_ollama_client() -> RequestsOllamaClient:
    """获取基于requests的Ollama客户端实例"""
    global _requests_ollama_client
    if _requests_ollama_client is None:
        _requests_ollama_client = RequestsOllamaClient()
    return _requests_ollama_client


async def close_requests_ollama_client():
    """关闭基于requests的Ollama客户端"""
    global _requests_ollama_client
    if _requests_ollama_client:
        await _requests_ollama_client.close()
        _requests_ollama_client = None