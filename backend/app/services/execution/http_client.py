"""
增强的HTTP客户端模块
支持完整的RESTful API调用、认证、重试、超时等
"""
from typing import Dict, List, Any, Optional, Union, Tuple
import asyncio
import json
import time
from dataclasses import dataclass, field
from enum import Enum
import aiohttp
import ssl
from urllib.parse import urljoin, urlparse

from app.core.logging import get_logger

logger = get_logger(__name__)


class AuthType(str, Enum):
    """认证类型"""
    NONE = "none"
    BEARER = "bearer"
    BASIC = "basic"
    API_KEY = "api_key"
    OAUTH2 = "oauth2"


@dataclass
class HttpConfig:
    """HTTP客户端配置"""
    base_url: str = ""
    timeout: int = 30
    max_retries: int = 3
    backoff_factor: float = 1.5
    verify_ssl: bool = True
    auth_type: AuthType = AuthType.NONE
    auth_credentials: Dict[str, Any] = field(default_factory=dict)
    default_headers: Dict[str, str] = field(default_factory=dict)
    
    def __post_init__(self):
        """初始化后处理"""
        if not self.default_headers:
            self.default_headers = {
                "Content-Type": "application/json",
                "Accept": "application/json",
                "User-Agent": "AIOperation-HttpClient/1.0"
            }


@dataclass
class HttpRequest:
    """HTTP请求定义"""
    method: str
    url: str
    headers: Optional[Dict[str, str]] = None
    params: Optional[Dict[str, Any]] = None
    json_data: Optional[Dict[str, Any]] = None
    data: Optional[Union[str, bytes, Dict[str, Any]]] = None
    files: Optional[Dict[str, Any]] = None
    timeout: Optional[int] = None
    retry_count: Optional[int] = None


@dataclass
class HttpResponse:
    """HTTP响应"""
    status_code: int
    headers: Dict[str, str]
    content: bytes
    text: str
    json_data: Optional[Dict[str, Any]] = None
    url: str = ""
    elapsed_ms: float = 0.0
    retry_count: int = 0
    
    @property
    def is_success(self) -> bool:
        """是否成功响应"""
        return 200 <= self.status_code < 300
    
    @property
    def is_client_error(self) -> bool:
        """是否客户端错误"""
        return 400 <= self.status_code < 500
    
    @property
    def is_server_error(self) -> bool:
        """是否服务器错误"""
        return 500 <= self.status_code < 600


class HttpClientError(Exception):
    """HTTP客户端异常"""
    
    def __init__(self, message: str, response: Optional[HttpResponse] = None, original_error: Optional[Exception] = None):
        super().__init__(message)
        self.response = response
        self.original_error = original_error


class EnhancedHttpClient:
    """增强的HTTP客户端"""
    
    def __init__(self, config: Optional[HttpConfig] = None):
        self.config = config or HttpConfig()
        self.session: Optional[aiohttp.ClientSession] = None
        self._connector: Optional[aiohttp.TCPConnector] = None
        
    async def __aenter__(self):
        """异步上下文管理器入口"""
        await self._ensure_session()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        await self.close()
    
    async def _ensure_session(self):
        """确保会话存在"""
        if self.session is None or self.session.closed:
            # 创建SSL上下文
            ssl_context = None
            if not self.config.verify_ssl:
                ssl_context = ssl.create_default_context()
                ssl_context.check_hostname = False
                ssl_context.verify_mode = ssl.CERT_NONE
            
            # 创建连接器
            self._connector = aiohttp.TCPConnector(
                ssl=ssl_context,
                limit=100,
                ttl_dns_cache=300,
                use_dns_cache=True
            )
            
            # 创建会话
            timeout = aiohttp.ClientTimeout(total=self.config.timeout)
            self.session = aiohttp.ClientSession(
                connector=self._connector,
                timeout=timeout,
                headers=self.config.default_headers
            )
            
            logger.info("HTTP session created", 
                       base_url=self.config.base_url,
                       timeout=self.config.timeout)
    
    async def close(self):
        """关闭客户端"""
        if self.session and not self.session.closed:
            await self.session.close()
        if self._connector:
            await self._connector.close()
        
        logger.info("HTTP client closed")
    
    async def request(self, request: HttpRequest) -> HttpResponse:
        """发送HTTP请求"""
        await self._ensure_session()
        
        # 构建完整URL
        full_url = self._build_url(request.url)
        
        # 准备请求参数
        kwargs = await self._prepare_request_kwargs(request)
        
        # 执行请求（带重试）
        max_retries = request.retry_count if request.retry_count is not None else self.config.max_retries
        
        last_error = None
        for attempt in range(max_retries + 1):
            try:
                start_time = time.time()
                
                async with self.session.request(
                    method=request.method.upper(),
                    url=full_url,
                    **kwargs
                ) as response:
                    
                    elapsed_ms = (time.time() - start_time) * 1000
                    
                    # 读取响应内容
                    content = await response.read()
                    text = content.decode('utf-8', errors='ignore')
                    
                    # 尝试解析JSON
                    json_data = None
                    if response.content_type and 'json' in response.content_type:
                        try:
                            json_data = json.loads(text)
                        except json.JSONDecodeError:
                            logger.warning("Failed to parse JSON response", url=full_url)
                    
                    # 构建响应对象
                    http_response = HttpResponse(
                        status_code=response.status,
                        headers=dict(response.headers),
                        content=content,
                        text=text,
                        json_data=json_data,
                        url=str(response.url),
                        elapsed_ms=elapsed_ms,
                        retry_count=attempt
                    )
                    
                    # 记录请求日志
                    logger.info("HTTP request completed",
                               method=request.method,
                               url=full_url,
                               status=response.status,
                               elapsed_ms=elapsed_ms,
                               attempt=attempt + 1)
                    
                    # 检查是否需要重试
                    if self._should_retry(http_response, attempt, max_retries):
                        await self._wait_for_retry(attempt)
                        continue
                    
                    return http_response
                    
            except asyncio.TimeoutError as e:
                last_error = e
                logger.warning("HTTP request timeout",
                             method=request.method,
                             url=full_url,
                             attempt=attempt + 1,
                             timeout=self.config.timeout)
                
                if attempt < max_retries:
                    await self._wait_for_retry(attempt)
                    continue
                else:
                    raise HttpClientError(f"Request timeout after {max_retries + 1} attempts", original_error=e)
            
            except aiohttp.ClientError as e:
                last_error = e
                logger.warning("HTTP client error",
                             method=request.method,
                             url=full_url,
                             attempt=attempt + 1,
                             error=str(e))
                
                if attempt < max_retries:
                    await self._wait_for_retry(attempt)
                    continue
                else:
                    raise HttpClientError(f"Client error after {max_retries + 1} attempts: {str(e)}", original_error=e)
            
            except Exception as e:
                last_error = e
                logger.error("Unexpected error in HTTP request",
                           method=request.method,
                           url=full_url,
                           attempt=attempt + 1,
                           error=str(e))
                
                if attempt < max_retries:
                    await self._wait_for_retry(attempt)
                    continue
                else:
                    raise HttpClientError(f"Unexpected error after {max_retries + 1} attempts: {str(e)}", original_error=e)
        
        # 不应该到达这里
        raise HttpClientError(f"Request failed after all attempts", original_error=last_error)
    
    async def get(self, url: str, **kwargs) -> HttpResponse:
        """GET请求"""
        request = HttpRequest(method="GET", url=url, **kwargs)
        return await self.request(request)
    
    async def post(self, url: str, **kwargs) -> HttpResponse:
        """POST请求"""
        request = HttpRequest(method="POST", url=url, **kwargs)
        return await self.request(request)
    
    async def put(self, url: str, **kwargs) -> HttpResponse:
        """PUT请求"""
        request = HttpRequest(method="PUT", url=url, **kwargs)
        return await self.request(request)
    
    async def delete(self, url: str, **kwargs) -> HttpResponse:
        """DELETE请求"""
        request = HttpRequest(method="DELETE", url=url, **kwargs)
        return await self.request(request)
    
    async def patch(self, url: str, **kwargs) -> HttpResponse:
        """PATCH请求"""
        request = HttpRequest(method="PATCH", url=url, **kwargs)
        return await self.request(request)
    
    def _build_url(self, path: str) -> str:
        """构建完整URL"""
        if path.startswith(('http://', 'https://')):
            return path
        
        if self.config.base_url:
            return urljoin(self.config.base_url.rstrip('/') + '/', path.lstrip('/'))
        
        return path
    
    async def _prepare_request_kwargs(self, request: HttpRequest) -> Dict[str, Any]:
        """准备请求参数"""
        kwargs = {}
        
        # 查询参数
        if request.params:
            kwargs['params'] = request.params
        
        # 请求头
        headers = {}
        if request.headers:
            headers.update(request.headers)
        
        # 添加认证头
        auth_header = await self._prepare_auth_header()
        if auth_header:
            headers.update(auth_header)
        
        if headers:
            kwargs['headers'] = headers
        
        # 请求体
        if request.json_data is not None:
            kwargs['json'] = request.json_data
        elif request.data is not None:
            kwargs['data'] = request.data
        
        # 文件上传
        if request.files:
            kwargs['data'] = aiohttp.FormData()
            for name, file_data in request.files.items():
                kwargs['data'].add_field(name, file_data)
        
        # 超时设置
        if request.timeout is not None:
            kwargs['timeout'] = aiohttp.ClientTimeout(total=request.timeout)
        
        return kwargs
    
    async def _prepare_auth_header(self) -> Optional[Dict[str, str]]:
        """准备认证头"""
        if self.config.auth_type == AuthType.NONE:
            return None
        
        elif self.config.auth_type == AuthType.BEARER:
            token = self.config.auth_credentials.get('token')
            if token:
                return {'Authorization': f'Bearer {token}'}
        
        elif self.config.auth_type == AuthType.BASIC:
            username = self.config.auth_credentials.get('username')
            password = self.config.auth_credentials.get('password')
            if username and password:
                import base64
                credentials = base64.b64encode(f'{username}:{password}'.encode()).decode()
                return {'Authorization': f'Basic {credentials}'}
        
        elif self.config.auth_type == AuthType.API_KEY:
            api_key = self.config.auth_credentials.get('api_key')
            header_name = self.config.auth_credentials.get('header_name', 'X-API-Key')
            if api_key:
                return {header_name: api_key}
        
        return None
    
    def _should_retry(self, response: HttpResponse, attempt: int, max_retries: int) -> bool:
        """判断是否应该重试"""
        if attempt >= max_retries:
            return False
        
        # 服务器错误或特定的客户端错误可以重试
        retry_status_codes = {408, 429, 500, 502, 503, 504}
        return response.status_code in retry_status_codes
    
    async def _wait_for_retry(self, attempt: int):
        """等待重试"""
        wait_time = self.config.backoff_factor ** attempt
        logger.info("Waiting for retry", attempt=attempt + 1, wait_time=wait_time)
        await asyncio.sleep(wait_time)


class HttpClientManager:
    """HTTP客户端管理器"""
    
    def __init__(self):
        self._clients: Dict[str, EnhancedHttpClient] = {}
        self._default_config = HttpConfig()
    
    def create_client(self, name: str, config: Optional[HttpConfig] = None) -> EnhancedHttpClient:
        """创建命名的HTTP客户端"""
        client_config = config or self._default_config
        client = EnhancedHttpClient(client_config)
        self._clients[name] = client
        
        logger.info("HTTP client created", name=name, base_url=client_config.base_url)
        
        return client
    
    def get_client(self, name: str) -> Optional[EnhancedHttpClient]:
        """获取命名的HTTP客户端"""
        return self._clients.get(name)
    
    def get_or_create_client(self, name: str, config: Optional[HttpConfig] = None) -> EnhancedHttpClient:
        """获取或创建HTTP客户端"""
        client = self.get_client(name)
        if client is None:
            client = self.create_client(name, config)
        return client
    
    async def close_client(self, name: str):
        """关闭指定的HTTP客户端"""
        client = self._clients.get(name)
        if client:
            await client.close()
            del self._clients[name]
            logger.info("HTTP client closed", name=name)
    
    async def close_all(self):
        """关闭所有HTTP客户端"""
        for name, client in list(self._clients.items()):
            await client.close()
        
        self._clients.clear()
        logger.info("All HTTP clients closed")
    
    def update_default_config(self, config: HttpConfig):
        """更新默认配置"""
        self._default_config = config
        logger.info("Default HTTP config updated", base_url=config.base_url)


# 全局HTTP客户端管理器
_http_manager: Optional[HttpClientManager] = None


def get_http_manager() -> HttpClientManager:
    """获取HTTP客户端管理器"""
    global _http_manager
    if _http_manager is None:
        _http_manager = HttpClientManager()
    return _http_manager


async def create_network_api_client(base_url: str = "http://localhost:8080", token: str = "test_token") -> EnhancedHttpClient:
    """创建网管API客户端"""
    config = HttpConfig(
        base_url=base_url,
        timeout=30,
        max_retries=3,
        auth_type=AuthType.BEARER,
        auth_credentials={"token": token}
    )
    
    manager = get_http_manager()
    return manager.get_or_create_client("network_api", config)


async def create_monitoring_client(base_url: str = "http://localhost:8081") -> EnhancedHttpClient:
    """创建监控API客户端"""
    config = HttpConfig(
        base_url=base_url,
        timeout=15,
        max_retries=2,
        auth_type=AuthType.NONE
    )
    
    manager = get_http_manager()
    return manager.get_or_create_client("monitoring", config)


# 便捷函数
async def quick_request(
    method: str,
    url: str,
    client_name: str = "default",
    **kwargs
) -> HttpResponse:
    """快速发送HTTP请求"""
    manager = get_http_manager()
    client = manager.get_or_create_client(client_name)
    
    request = HttpRequest(method=method, url=url, **kwargs)
    return await client.request(request)


async def test_http_client():
    """测试HTTP客户端功能"""
    # 创建测试客户端
    config = HttpConfig(
        base_url="https://httpbin.org",
        timeout=10,
        max_retries=2
    )
    
    async with EnhancedHttpClient(config) as client:
        # 测试GET请求
        response = await client.get("/get", params={"test": "value"})
        print(f"GET response: {response.status_code}")
        
        # 测试POST请求
        response = await client.post("/post", json_data={"key": "value"})
        print(f"POST response: {response.status_code}")
        
        # 测试错误处理
        try:
            response = await client.get("/status/404")
            print(f"404 response: {response.status_code}")
        except HttpClientError as e:
            print(f"HTTP error handled: {e}")


if __name__ == "__main__":
    asyncio.run(test_http_client())