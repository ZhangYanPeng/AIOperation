"""
HTTP请求自动构建和发送机制
"""
import asyncio
import json
import time
from typing import Dict, List, Any, Optional, Union, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
import aiohttp
import ssl
from urllib.parse import urljoin, urlparse, parse_qs, urlencode
from app.services.execution.interface_metadata import ApiEndpoint, Parameter, ParameterLocation, HttpMethod
from app.services.execution.parameter_generator import GeneratedParameter, get_parameter_generator
from app.core.logging import get_logger

logger = get_logger(__name__)


class RequestStatus(str, Enum):
    """请求状态"""
    PENDING = "pending"
    BUILDING = "building"
    SENDING = "sending"
    SUCCESS = "success"
    FAILED = "failed"
    TIMEOUT = "timeout"
    CANCELLED = "cancelled"


class AuthType(str, Enum):
    """认证类型"""
    NONE = "none"
    BASIC = "basic"
    BEARER = "bearer"
    API_KEY = "api_key"
    OAUTH2 = "oauth2"
    CUSTOM = "custom"


@dataclass
class AuthConfig:
    """认证配置"""
    type: AuthType
    credentials: Dict[str, Any]
    headers: Optional[Dict[str, str]] = None


@dataclass
class RequestContext:
    """请求上下文"""
    session_id: str
    user_id: str
    request_id: str
    execution_mode: str = "auto"  # auto, manual, dry_run
    retry_count: int = 0
    max_retries: int = 3
    timeout: int = 30
    follow_redirects: bool = True
    verify_ssl: bool = True
    custom_headers: Optional[Dict[str, str]] = None
    auth_config: Optional[AuthConfig] = None


@dataclass
class HttpRequest:
    """HTTP请求定义"""
    method: HttpMethod
    url: str
    headers: Dict[str, str]
    params: Optional[Dict[str, Any]] = None
    data: Optional[Union[str, bytes, Dict[str, Any]]] = None
    json: Optional[Dict[str, Any]] = None
    files: Optional[Dict[str, Any]] = None
    timeout: int = 30
    allow_redirects: bool = True
    verify_ssl: bool = True


@dataclass
class HttpResponse:
    """HTTP响应"""
    status_code: int
    headers: Dict[str, str]
    content: Union[str, bytes]
    json_data: Optional[Dict[str, Any]] = None
    encoding: str = "utf-8"
    elapsed_time: float = 0.0
    final_url: str = ""
    cookies: Optional[Dict[str, str]] = None


@dataclass
class ExecutionResult:
    """执行结果"""
    request_id: str
    endpoint_id: str
    status: RequestStatus
    request: Optional[HttpRequest] = None
    response: Optional[HttpResponse] = None
    error_message: Optional[str] = None
    execution_time: float = 0.0
    retry_count: int = 0
    generated_parameters: Optional[Dict[str, GeneratedParameter]] = None
    validation_errors: Optional[List[str]] = None
    start_time: float = 0.0
    end_time: float = 0.0


class HttpRequestBuilder:
    """HTTP请求构建器"""
    
    def __init__(self):
        self.parameter_generator = get_parameter_generator()
    
    async def build_request(
        self,
        endpoint: ApiEndpoint,
        generated_params: Dict[str, GeneratedParameter],
        context: RequestContext
    ) -> Tuple[HttpRequest, List[str]]:
        """构建HTTP请求"""
        try:
            errors = []
            
            # 1. 构建URL
            url, url_errors = self._build_url(endpoint, generated_params)
            errors.extend(url_errors)
            
            # 2. 构建headers
            headers, header_errors = self._build_headers(endpoint, generated_params, context)
            errors.extend(header_errors)
            
            # 3. 构建查询参数
            query_params, query_errors = self._build_query_params(endpoint, generated_params)
            errors.extend(query_errors)
            
            # 4. 构建请求体
            body_data, json_data, files_data, body_errors = self._build_body(endpoint, generated_params)
            errors.extend(body_errors)
            
            # 5. 应用认证
            auth_headers, auth_errors = self._apply_authentication(context.auth_config, headers)
            errors.extend(auth_errors)
            headers.update(auth_headers)
            
            # 6. 创建请求对象
            request = HttpRequest(
                method=endpoint.method,
                url=url,
                headers=headers,
                params=query_params,
                data=body_data,
                json=json_data,
                files=files_data,
                timeout=context.timeout,
                allow_redirects=context.follow_redirects,
                verify_ssl=context.verify_ssl
            )
            
            logger.info(f"Built HTTP request for {endpoint.id}: {endpoint.method} {url}")
            return request, errors
            
        except Exception as e:
            logger.error(f"Failed to build request for {endpoint.id}: {e}")
            return None, [f"Request building failed: {str(e)}"]
    
    def _build_url(
        self, 
        endpoint: ApiEndpoint, 
        generated_params: Dict[str, GeneratedParameter]
    ) -> Tuple[str, List[str]]:
        """构建URL"""
        errors = []
        
        try:
            # 基础URL
            base_url = endpoint.base_url.rstrip('/')
            path = endpoint.path
            
            # 替换路径参数
            for param_name, generated_param in generated_params.items():
                # 查找对应的参数定义
                param_def = None
                for param in endpoint.parameters:
                    if param.name == param_name and param.location == ParameterLocation.PATH:
                        param_def = param
                        break
                
                if param_def and generated_param.validation_passed:
                    # 替换路径中的参数占位符
                    placeholder_patterns = [
                        f"{{{param_name}}}",
                        f":{param_name}",
                        f"<{param_name}>",
                        f"[{param_name}]"
                    ]
                    
                    for pattern in placeholder_patterns:
                        if pattern in path:
                            path = path.replace(pattern, str(generated_param.value))
                            break
            
            # 检查是否还有未替换的路径参数
            import re
            remaining_params = re.findall(r'\{(\w+)\}|:(\w+)|<(\w+)>|\[(\w+)\]', path)
            if remaining_params:
                flat_params = [p for group in remaining_params for p in group if p]
                errors.append(f"未替换的路径参数: {', '.join(flat_params)}")
            
            # 组合完整URL
            full_url = urljoin(base_url + '/', path.lstrip('/'))
            return full_url, errors
            
        except Exception as e:
            errors.append(f"URL构建失败: {str(e)}")
            return "", errors
    
    def _build_headers(
        self,
        endpoint: ApiEndpoint,
        generated_params: Dict[str, GeneratedParameter],
        context: RequestContext
    ) -> Tuple[Dict[str, str], List[str]]:
        """构建请求头"""
        errors = []
        headers = {}
        
        try:
            # 默认headers
            headers.update({
                'User-Agent': 'AIOperation-AutoExecutor/1.0',
                'Accept': 'application/json, text/plain, */*',
                'Accept-Encoding': 'gzip, deflate',
                'Connection': 'keep-alive'
            })
            
            # 从参数中提取header参数
            for param_name, generated_param in generated_params.items():
                # 查找header参数
                param_def = None
                for param in endpoint.parameters:
                    if param.name == param_name and param.location == ParameterLocation.HEADER:
                        param_def = param
                        break
                
                if param_def and generated_param.validation_passed and generated_param.value is not None:
                    headers[param_name] = str(generated_param.value)
            
            # 应用自定义headers
            if context.custom_headers:
                headers.update(context.custom_headers)
            
            # 根据请求体类型设置Content-Type
            has_json_body = any(
                param.location == ParameterLocation.BODY and 'json' in param.name.lower()
                for param in endpoint.parameters
            )
            
            has_form_body = any(
                param.location == ParameterLocation.FORM
                for param in endpoint.parameters
            )
            
            if has_json_body and 'Content-Type' not in headers:
                headers['Content-Type'] = 'application/json'
            elif has_form_body and 'Content-Type' not in headers:
                headers['Content-Type'] = 'application/x-www-form-urlencoded'
            
            return headers, errors
            
        except Exception as e:
            errors.append(f"Headers构建失败: {str(e)}")
            return headers, errors
    
    def _build_query_params(
        self,
        endpoint: ApiEndpoint,
        generated_params: Dict[str, GeneratedParameter]
    ) -> Tuple[Dict[str, Any], List[str]]:
        """构建查询参数"""
        errors = []
        query_params = {}
        
        try:
            for param_name, generated_param in generated_params.items():
                # 查找query参数
                param_def = None
                for param in endpoint.parameters:
                    if param.name == param_name and param.location == ParameterLocation.QUERY:
                        param_def = param
                        break
                
                if param_def and generated_param.validation_passed and generated_param.value is not None:
                    query_params[param_name] = generated_param.value
            
            return query_params, errors
            
        except Exception as e:
            errors.append(f"查询参数构建失败: {str(e)}")
            return query_params, errors
    
    def _build_body(
        self,
        endpoint: ApiEndpoint,
        generated_params: Dict[str, GeneratedParameter]
    ) -> Tuple[Optional[Any], Optional[Dict[str, Any]], Optional[Dict[str, Any]], List[str]]:
        """构建请求体"""
        errors = []
        body_data = None
        json_data = None
        files_data = None
        
        try:
            # 分别处理不同类型的body参数
            json_params = {}
            form_params = {}
            file_params = {}
            raw_body = None
            
            for param_name, generated_param in generated_params.items():
                # 查找body相关参数
                param_def = None
                for param in endpoint.parameters:
                    if param.name == param_name:
                        param_def = param
                        break
                
                if not param_def or not generated_param.validation_passed or generated_param.value is None:
                    continue
                
                if param_def.location == ParameterLocation.BODY:
                    # JSON body
                    if isinstance(generated_param.value, (dict, list)):
                        json_data = generated_param.value
                    else:
                        raw_body = generated_param.value
                
                elif param_def.location == ParameterLocation.FORM:
                    if param_def.type.value == 'file':
                        file_params[param_name] = generated_param.value
                    else:
                        form_params[param_name] = generated_param.value
            
            # 构建最终的body数据
            if json_data is not None:
                # JSON请求体
                pass  # json_data已经设置
            elif form_params or file_params:
                # 表单数据
                if file_params:
                    files_data = file_params
                    body_data = form_params if form_params else None
                else:
                    body_data = form_params
            elif raw_body is not None:
                # 原始数据
                body_data = raw_body
            
            return body_data, json_data, files_data, errors
            
        except Exception as e:
            errors.append(f"请求体构建失败: {str(e)}")
            return body_data, json_data, files_data, errors
    
    def _apply_authentication(
        self,
        auth_config: Optional[AuthConfig],
        headers: Dict[str, str]
    ) -> Tuple[Dict[str, str], List[str]]:
        """应用认证"""
        errors = []
        auth_headers = {}
        
        try:
            if not auth_config or auth_config.type == AuthType.NONE:
                return auth_headers, errors
            
            if auth_config.type == AuthType.BASIC:
                # Basic认证
                import base64
                username = auth_config.credentials.get('username', '')
                password = auth_config.credentials.get('password', '')
                credentials = base64.b64encode(f"{username}:{password}".encode()).decode()
                auth_headers['Authorization'] = f"Basic {credentials}"
            
            elif auth_config.type == AuthType.BEARER:
                # Bearer token认证
                token = auth_config.credentials.get('token', '')
                auth_headers['Authorization'] = f"Bearer {token}"
            
            elif auth_config.type == AuthType.API_KEY:
                # API Key认证
                api_key = auth_config.credentials.get('api_key', '')
                key_name = auth_config.credentials.get('key_name', 'X-API-Key')
                auth_headers[key_name] = api_key
            
            elif auth_config.type == AuthType.CUSTOM:
                # 自定义认证headers
                if auth_config.headers:
                    auth_headers.update(auth_config.headers)
            
            return auth_headers, errors
            
        except Exception as e:
            errors.append(f"认证配置失败: {str(e)}")
            return auth_headers, errors


class HttpRequestExecutor:
    """HTTP请求执行器"""
    
    def __init__(self):
        self.request_builder = HttpRequestBuilder()
        self.active_sessions = {}
        self.execution_history = {}
    
    async def execute_request(
        self,
        endpoint: ApiEndpoint,
        generated_params: Dict[str, GeneratedParameter],
        context: RequestContext
    ) -> ExecutionResult:
        """执行HTTP请求"""
        start_time = time.time()
        
        result = ExecutionResult(
            request_id=context.request_id,
            endpoint_id=endpoint.id,
            status=RequestStatus.BUILDING,
            generated_parameters=generated_params,
            start_time=start_time
        )
        
        try:
            # 1. 构建请求
            request, build_errors = await self.request_builder.build_request(
                endpoint, generated_params, context
            )
            
            if build_errors:
                result.validation_errors = build_errors
                result.status = RequestStatus.FAILED
                result.error_message = "Request building failed: " + "; ".join(build_errors)
                return result
            
            result.request = request
            result.status = RequestStatus.SENDING
            
            # 2. 发送请求
            response, send_error = await self._send_request(request, context)
            
            if send_error:
                result.status = RequestStatus.FAILED
                result.error_message = send_error
            else:
                result.response = response
                result.status = RequestStatus.SUCCESS
            
            result.end_time = time.time()
            result.execution_time = result.end_time - start_time
            
            # 3. 记录执行历史
            self.execution_history[context.request_id] = result
            
            logger.info(f"Request executed: {endpoint.id}, Status: {result.status}, Time: {result.execution_time:.2f}s")
            return result
            
        except Exception as e:
            result.status = RequestStatus.FAILED
            result.error_message = f"Execution failed: {str(e)}"
            result.end_time = time.time()
            result.execution_time = result.end_time - start_time
            
            logger.error(f"Request execution failed for {endpoint.id}: {e}")
            return result
    
    async def _send_request(
        self,
        request: HttpRequest,
        context: RequestContext
    ) -> Tuple[Optional[HttpResponse], Optional[str]]:
        """发送HTTP请求"""
        try:
            # 创建SSL上下文
            ssl_context = None
            if not request.verify_ssl:
                ssl_context = ssl.create_default_context()
                ssl_context.check_hostname = False
                ssl_context.verify_mode = ssl.CERT_NONE
            
            # 创建连接器
            connector = aiohttp.TCPConnector(
                ssl=ssl_context,
                limit=100,
                limit_per_host=30,
                keepalive_timeout=30
            )
            
            # 创建会话
            timeout = aiohttp.ClientTimeout(total=request.timeout)
            
            async with aiohttp.ClientSession(
                connector=connector,
                timeout=timeout,
                headers=request.headers
            ) as session:
                
                # 准备请求参数
                request_kwargs = {
                    'allow_redirects': request.allow_redirects,
                    'params': request.params
                }
                
                # 添加请求体
                if request.json is not None:
                    request_kwargs['json'] = request.json
                elif request.data is not None:
                    request_kwargs['data'] = request.data
                
                # 添加文件
                if request.files:
                    # 处理文件上传
                    form_data = aiohttp.FormData()
                    for key, value in request.files.items():
                        if hasattr(value, 'read'):  # 文件对象
                            form_data.add_field(key, value)
                        else:  # 文件路径或内容
                            form_data.add_field(key, value)
                    request_kwargs['data'] = form_data
                
                # 发送请求
                start_time = time.time()
                
                async with session.request(
                    method=request.method.value,
                    url=request.url,
                    **request_kwargs
                ) as response:
                    
                    end_time = time.time()
                    elapsed_time = end_time - start_time
                    
                    # 读取响应内容
                    content = await response.read()
                    
                    # 尝试解析JSON
                    json_data = None
                    try:
                        if response.content_type and 'json' in response.content_type:
                            json_data = await response.json()
                    except:
                        pass
                    
                    # 构建响应对象
                    http_response = HttpResponse(
                        status_code=response.status,
                        headers=dict(response.headers),
                        content=content.decode('utf-8', errors='ignore'),
                        json_data=json_data,
                        encoding=response.charset or 'utf-8',
                        elapsed_time=elapsed_time,
                        final_url=str(response.url),
                        cookies=dict(response.cookies) if response.cookies else None
                    )
                    
                    return http_response, None
        
        except asyncio.TimeoutError:
            return None, "Request timeout"
        except aiohttp.ClientError as e:
            return None, f"Client error: {str(e)}"
        except Exception as e:
            return None, f"Unexpected error: {str(e)}"
    
    async def execute_with_retry(
        self,
        endpoint: ApiEndpoint,
        generated_params: Dict[str, GeneratedParameter],
        context: RequestContext
    ) -> ExecutionResult:
        """带重试的请求执行"""
        last_result = None
        
        for attempt in range(context.max_retries + 1):
            context.retry_count = attempt
            
            result = await self.execute_request(endpoint, generated_params, context)
            last_result = result
            
            # 检查是否需要重试
            if result.status == RequestStatus.SUCCESS:
                break
            
            if attempt < context.max_retries:
                # 判断是否应该重试
                should_retry = self._should_retry(result)
                
                if should_retry:
                    # 计算重试延迟
                    delay = self._calculate_retry_delay(attempt)
                    logger.info(f"Retrying request {context.request_id} in {delay}s (attempt {attempt + 1}/{context.max_retries})")
                    await asyncio.sleep(delay)
                else:
                    break
            
        return last_result
    
    def _should_retry(self, result: ExecutionResult) -> bool:
        """判断是否应该重试"""
        if result.status == RequestStatus.SUCCESS:
            return False
        
        # 网络错误通常可以重试
        if result.status in [RequestStatus.TIMEOUT, RequestStatus.FAILED]:
            if result.response is None:
                return True
            
            # 5xx错误可以重试
            if result.response.status_code >= 500:
                return True
            
            # 429 (Too Many Requests) 可以重试
            if result.response.status_code == 429:
                return True
        
        return False
    
    def _calculate_retry_delay(self, attempt: int) -> float:
        """计算重试延迟（指数退避）"""
        base_delay = 1.0
        max_delay = 30.0
        delay = base_delay * (2 ** attempt)
        return min(delay, max_delay)
    
    async def cancel_request(self, request_id: str) -> bool:
        """取消请求"""
        # 这里可以实现请求取消逻辑
        # 由于aiohttp的限制，实际取消可能比较复杂
        logger.info(f"Request cancellation requested: {request_id}")
        return True
    
    def get_execution_result(self, request_id: str) -> Optional[ExecutionResult]:
        """获取执行结果"""
        return self.execution_history.get(request_id)
    
    def get_execution_history(
        self,
        limit: int = 100,
        status_filter: Optional[RequestStatus] = None
    ) -> List[ExecutionResult]:
        """获取执行历史"""
        results = list(self.execution_history.values())
        
        # 状态过滤
        if status_filter:
            results = [r for r in results if r.status == status_filter]
        
        # 按时间排序并限制数量
        results.sort(key=lambda x: x.start_time, reverse=True)
        return results[:limit]


# 全局实例
_request_executor: Optional[HttpRequestExecutor] = None


def get_request_executor() -> HttpRequestExecutor:
    """获取请求执行器实例"""
    global _request_executor
    if _request_executor is None:
        _request_executor = HttpRequestExecutor()
    return _request_executor