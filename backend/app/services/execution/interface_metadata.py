"""
HTTP接口元数据提取和结构化存储
"""
import re
import json
import yaml
from typing import Dict, List, Any, Optional, Union, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
import requests
from urllib.parse import urljoin, urlparse
from app.core.logging import get_logger

logger = get_logger(__name__)


class HttpMethod(str, Enum):
    """HTTP方法"""
    GET = "GET"
    POST = "POST"
    PUT = "PUT"
    DELETE = "DELETE"
    PATCH = "PATCH"
    HEAD = "HEAD"
    OPTIONS = "OPTIONS"


class ParameterType(str, Enum):
    """参数类型"""
    STRING = "string"
    INTEGER = "integer"
    NUMBER = "number"
    BOOLEAN = "boolean"
    ARRAY = "array"
    OBJECT = "object"
    FILE = "file"


class ParameterLocation(str, Enum):
    """参数位置"""
    PATH = "path"
    QUERY = "query"
    HEADER = "header"
    BODY = "body"
    FORM = "form"


@dataclass
class Parameter:
    """接口参数定义"""
    name: str
    type: ParameterType
    location: ParameterLocation
    required: bool = False
    description: str = ""
    default_value: Any = None
    example: Any = None
    enum_values: Optional[List[Any]] = None
    format: Optional[str] = None  # 如 date, email, uuid 等
    pattern: Optional[str] = None  # 正则表达式
    min_length: Optional[int] = None
    max_length: Optional[int] = None
    minimum: Optional[Union[int, float]] = None
    maximum: Optional[Union[int, float]] = None


@dataclass
class Response:
    """响应定义"""
    status_code: int
    description: str
    content_type: str = "application/json"
    schema: Optional[Dict[str, Any]] = None
    example: Optional[Any] = None


@dataclass
class ApiEndpoint:
    """API端点定义"""
    id: str  # 唯一标识符
    name: str  # 端点名称
    description: str
    method: HttpMethod
    path: str  # URL路径模板
    base_url: str  # 基础URL
    parameters: List[Parameter]
    responses: List[Response]
    tags: List[str] = None
    auth_required: bool = False
    auth_type: str = ""  # bearer, basic, api_key 等
    rate_limit: Optional[Dict[str, Any]] = None
    timeout: int = 30
    deprecated: bool = False
    version: str = "1.0"
    created_at: float = 0
    updated_at: float = 0


class InterfaceMetadataExtractor:
    """接口元数据提取器"""
    
    def __init__(self):
        self.supported_formats = ['openapi', 'swagger', 'markdown', 'postman']
        
    async def extract_from_openapi(self, openapi_spec: Union[str, Dict]) -> List[ApiEndpoint]:
        """从OpenAPI规范提取接口元数据"""
        try:
            if isinstance(openapi_spec, str):
                # 如果是URL，则获取内容
                if openapi_spec.startswith(('http://', 'https://')):
                    response = requests.get(openapi_spec)
                    response.raise_for_status()
                    spec_data = response.json()
                else:
                    # 如果是文件路径或JSON字符串
                    try:
                        spec_data = json.loads(openapi_spec)
                    except json.JSONDecodeError:
                        # 尝试作为YAML解析
                        spec_data = yaml.safe_load(openapi_spec)
            else:
                spec_data = openapi_spec
            
            endpoints = []
            base_url = self._extract_base_url(spec_data)
            
            paths = spec_data.get('paths', {})
            
            for path, path_item in paths.items():
                for method, operation in path_item.items():
                    if method.upper() in [m.value for m in HttpMethod]:
                        endpoint = self._parse_openapi_operation(
                            path, method.upper(), operation, base_url, spec_data
                        )
                        if endpoint:
                            endpoints.append(endpoint)
            
            logger.info(f"Extracted {len(endpoints)} endpoints from OpenAPI spec")
            return endpoints
            
        except Exception as e:
            logger.error(f"Failed to extract from OpenAPI: {e}")
            return []
    
    def _extract_base_url(self, spec_data: Dict) -> str:
        """提取基础URL"""
        # OpenAPI 3.x
        if 'servers' in spec_data and spec_data['servers']:
            return spec_data['servers'][0].get('url', '')
        
        # Swagger 2.x
        schemes = spec_data.get('schemes', ['https'])
        host = spec_data.get('host', '')
        base_path = spec_data.get('basePath', '')
        
        if host:
            return f"{schemes[0]}://{host}{base_path}"
        
        return ""
    
    def _parse_openapi_operation(
        self, 
        path: str, 
        method: str, 
        operation: Dict, 
        base_url: str,
        spec_data: Dict
    ) -> Optional[ApiEndpoint]:
        """解析OpenAPI操作"""
        try:
            operation_id = operation.get('operationId', f"{method}_{path.replace('/', '_')}")
            
            # 解析参数
            parameters = []
            
            # 路径参数
            path_params = operation.get('parameters', [])
            for param in path_params:
                parameters.append(self._parse_openapi_parameter(param))
            
            # 请求体参数（OpenAPI 3.x）
            if 'requestBody' in operation:
                body_param = self._parse_request_body(operation['requestBody'])
                if body_param:
                    parameters.append(body_param)
            
            # 解析响应
            responses = []
            for status_code, response_spec in operation.get('responses', {}).items():
                try:
                    status_int = int(status_code) if status_code.isdigit() else 200
                    response = Response(
                        status_code=status_int,
                        description=response_spec.get('description', ''),
                        content_type='application/json',
                        schema=self._extract_response_schema(response_spec),
                        example=self._extract_response_example(response_spec)
                    )
                    responses.append(response)
                except ValueError:
                    continue
            
            # 创建端点
            endpoint = ApiEndpoint(
                id=operation_id,
                name=operation.get('summary', operation_id),
                description=operation.get('description', ''),
                method=HttpMethod(method),
                path=path,
                base_url=base_url,
                parameters=parameters,
                responses=responses,
                tags=operation.get('tags', []),
                auth_required=self._check_auth_required(operation, spec_data),
                deprecated=operation.get('deprecated', False)
            )
            
            return endpoint
            
        except Exception as e:
            logger.error(f"Failed to parse operation {method} {path}: {e}")
            return None
    
    def _parse_openapi_parameter(self, param: Dict) -> Parameter:
        """解析OpenAPI参数"""
        param_in = param.get('in', 'query')
        location_map = {
            'path': ParameterLocation.PATH,
            'query': ParameterLocation.QUERY,
            'header': ParameterLocation.HEADER,
            'formData': ParameterLocation.FORM
        }
        
        # 获取参数schema
        schema = param.get('schema', param)  # OpenAPI 3.x vs 2.x
        
        return Parameter(
            name=param.get('name', ''),
            type=ParameterType(schema.get('type', 'string')),
            location=location_map.get(param_in, ParameterLocation.QUERY),
            required=param.get('required', False),
            description=param.get('description', ''),
            default_value=schema.get('default'),
            example=param.get('example', schema.get('example')),
            enum_values=schema.get('enum'),
            format=schema.get('format'),
            pattern=schema.get('pattern'),
            min_length=schema.get('minLength'),
            max_length=schema.get('maxLength'),
            minimum=schema.get('minimum'),
            maximum=schema.get('maximum')
        )
    
    def _parse_request_body(self, request_body: Dict) -> Optional[Parameter]:
        """解析请求体参数"""
        try:
            content = request_body.get('content', {})
            
            # 优先选择 application/json
            if 'application/json' in content:
                schema = content['application/json'].get('schema', {})
                return Parameter(
                    name='body',
                    type=ParameterType.OBJECT,
                    location=ParameterLocation.BODY,
                    required=request_body.get('required', False),
                    description=request_body.get('description', ''),
                    example=content['application/json'].get('example')
                )
            
            # 其他内容类型
            for content_type, content_spec in content.items():
                schema = content_spec.get('schema', {})
                param_type = ParameterType.OBJECT
                location = ParameterLocation.BODY
                
                if 'multipart/form-data' in content_type:
                    location = ParameterLocation.FORM
                elif 'application/x-www-form-urlencoded' in content_type:
                    location = ParameterLocation.FORM
                
                return Parameter(
                    name='body',
                    type=param_type,
                    location=location,
                    required=request_body.get('required', False),
                    description=request_body.get('description', ''),
                    example=content_spec.get('example')
                )
            
        except Exception as e:
            logger.error(f"Failed to parse request body: {e}")
        
        return None
    
    def _extract_response_schema(self, response_spec: Dict) -> Optional[Dict]:
        """提取响应Schema"""
        try:
            # OpenAPI 3.x
            content = response_spec.get('content', {})
            if 'application/json' in content:
                return content['application/json'].get('schema')
            
            # Swagger 2.x
            return response_spec.get('schema')
            
        except Exception:
            return None
    
    def _extract_response_example(self, response_spec: Dict) -> Any:
        """提取响应示例"""
        try:
            # OpenAPI 3.x
            content = response_spec.get('content', {})
            if 'application/json' in content:
                return content['application/json'].get('example')
            
            # Swagger 2.x
            return response_spec.get('examples', {}).get('application/json')
            
        except Exception:
            return None
    
    def _check_auth_required(self, operation: Dict, spec_data: Dict) -> bool:
        """检查是否需要认证"""
        # 检查操作级别的安全要求
        security = operation.get('security', spec_data.get('security', []))
        return len(security) > 0
    
    async def extract_from_markdown(self, markdown_content: str, base_url: str = "") -> List[ApiEndpoint]:
        """从Markdown文档提取接口元数据"""
        try:
            endpoints = []
            
            # 使用正则表达式匹配API文档模式
            # 匹配标题和HTTP方法
            method_pattern = r'#{1,3}\s+(GET|POST|PUT|DELETE|PATCH)\s+(.+?)(?:\n|$)'
            method_matches = re.finditer(method_pattern, markdown_content, re.IGNORECASE)
            
            for match in method_matches:
                method = match.group(1).upper()
                title_line = match.group(2).strip()
                
                # 提取路径
                path_match = re.search(r'`([^`]+)`', title_line)
                if not path_match:
                    # 尝试其他模式
                    path_match = re.search(r'/[\w/{}.-]+', title_line)
                
                if path_match:
                    path = path_match.group(1) if '`' in title_line else path_match.group(0)
                    
                    # 查找这个端点的详细信息
                    endpoint_content = self._extract_endpoint_section(
                        markdown_content, match.start(), method, path
                    )
                    
                    endpoint = self._parse_markdown_endpoint(
                        method, path, title_line, endpoint_content, base_url
                    )
                    
                    if endpoint:
                        endpoints.append(endpoint)
            
            logger.info(f"Extracted {len(endpoints)} endpoints from Markdown")
            return endpoints
            
        except Exception as e:
            logger.error(f"Failed to extract from Markdown: {e}")
            return []
    
    def _extract_endpoint_section(self, content: str, start_pos: int, method: str, path: str) -> str:
        """提取端点的详细内容段落"""
        # 找到下一个HTTP方法标题的位置
        next_method_pattern = r'#{1,3}\s+(GET|POST|PUT|DELETE|PATCH)\s+'
        next_match = re.search(next_method_pattern, content[start_pos + 100:], re.IGNORECASE)
        
        if next_match:
            end_pos = start_pos + 100 + next_match.start()
            return content[start_pos:end_pos]
        else:
            return content[start_pos:]
    
    def _parse_markdown_endpoint(
        self, 
        method: str, 
        path: str, 
        title_line: str, 
        content: str, 
        base_url: str
    ) -> Optional[ApiEndpoint]:
        """解析Markdown格式的端点信息"""
        try:
            endpoint_id = f"{method}_{path.replace('/', '_').replace('{', '').replace('}', '')}"
            
            # 提取描述
            description_match = re.search(r'#{1,3}.*?\n\n(.*?)(?:\n#{1,3}|\n\*\*|\n\||\Z)', content, re.DOTALL)
            description = description_match.group(1).strip() if description_match else ""
            
            # 解析参数
            parameters = self._parse_markdown_parameters(content)
            
            # 解析响应
            responses = self._parse_markdown_responses(content)
            
            # 如果没有找到响应，添加默认响应
            if not responses:
                responses = [Response(
                    status_code=200,
                    description="Success",
                    content_type="application/json"
                )]
            
            endpoint = ApiEndpoint(
                id=endpoint_id,
                name=title_line.replace(f"{method}", "").strip(),
                description=description,
                method=HttpMethod(method),
                path=path,
                base_url=base_url,
                parameters=parameters,
                responses=responses,
                tags=self._extract_markdown_tags(content)
            )
            
            return endpoint
            
        except Exception as e:
            logger.error(f"Failed to parse markdown endpoint {method} {path}: {e}")
            return None
    
    def _parse_markdown_parameters(self, content: str) -> List[Parameter]:
        """从Markdown内容解析参数"""
        parameters = []
        
        # 查找参数表格
        table_pattern = r'\|[^|]*参数[^|]*\|.*?\n((?:\|.*?\n)*)'
        table_match = re.search(table_pattern, content, re.IGNORECASE | re.DOTALL)
        
        if table_match:
            table_content = table_match.group(1)
            # 解析表格行
            for line in table_content.split('\n'):
                if '|' in line and line.count('|') >= 4:
                    cells = [cell.strip() for cell in line.split('|')]
                    if len(cells) >= 5 and cells[1]:  # 至少有参数名
                        try:
                            param = Parameter(
                                name=cells[1],
                                type=ParameterType(cells[2].lower() if cells[2].lower() in [t.value for t in ParameterType] else 'string'),
                                location=ParameterLocation.QUERY,  # 默认为query参数
                                required='必需' in cells[3] or 'required' in cells[3].lower(),
                                description=cells[4] if len(cells) > 4 else ""
                            )
                            
                            # 根据参数名推断位置
                            if '{' + param.name + '}' in content:
                                param.location = ParameterLocation.PATH
                            elif 'header' in param.description.lower():
                                param.location = ParameterLocation.HEADER
                            
                            parameters.append(param)
                        except:
                            continue
        
        # 查找路径参数
        path_params = re.findall(r'\{(\w+)\}', content)
        for param_name in path_params:
            # 检查是否已经添加
            if not any(p.name == param_name for p in parameters):
                parameters.append(Parameter(
                    name=param_name,
                    type=ParameterType.STRING,
                    location=ParameterLocation.PATH,
                    required=True,
                    description=f"Path parameter: {param_name}"
                ))
        
        return parameters
    
    def _parse_markdown_responses(self, content: str) -> List[Response]:
        """从Markdown内容解析响应"""
        responses = []
        
        # 查找响应相关的内容
        response_patterns = [
            r'响应.*?(\d{3})',
            r'Response.*?(\d{3})',
            r'返回.*?(\d{3})',
            r'HTTP\s+(\d{3})'
        ]
        
        found_codes = set()
        for pattern in response_patterns:
            matches = re.finditer(pattern, content, re.IGNORECASE)
            for match in matches:
                status_code = int(match.group(1))
                if status_code not in found_codes:
                    found_codes.add(status_code)
                    
                    # 查找响应描述
                    context = content[max(0, match.start()-100):match.end()+200]
                    desc_match = re.search(r'(?:响应|Response|返回)[^\n]*?([^\n]+)', context, re.IGNORECASE)
                    description = desc_match.group(1).strip() if desc_match else "Response"
                    
                    responses.append(Response(
                        status_code=status_code,
                        description=description,
                        content_type="application/json"
                    ))
        
        return responses
    
    def _extract_markdown_tags(self, content: str) -> List[str]:
        """从Markdown内容提取标签"""
        tags = []
        
        # 查找标签相关的内容
        tag_patterns = [
            r'标签[:：]\s*([^\n]+)',
            r'Tags?[:：]\s*([^\n]+)',
            r'分类[:：]\s*([^\n]+)',
            r'Category[:：]\s*([^\n]+)'
        ]
        
        for pattern in tag_patterns:
            match = re.search(pattern, content, re.IGNORECASE)
            if match:
                tag_text = match.group(1)
                # 分割标签
                tags.extend([tag.strip() for tag in re.split(r'[,，、]', tag_text) if tag.strip()])
                break
        
        return tags


class InterfaceMetadataStorage:
    """接口元数据存储管理"""
    
    def __init__(self):
        self.endpoints = {}  # 内存存储，实际应用中应该使用数据库
        self.categories = {}  # 分类存储
        
    async def store_endpoint(self, endpoint: ApiEndpoint) -> bool:
        """存储接口端点"""
        try:
            # 设置时间戳
            import time
            current_time = time.time()
            
            if not endpoint.created_at:
                endpoint.created_at = current_time
            endpoint.updated_at = current_time
            
            # 存储端点
            self.endpoints[endpoint.id] = endpoint
            
            # 更新分类索引
            for tag in endpoint.tags or []:
                if tag not in self.categories:
                    self.categories[tag] = []
                if endpoint.id not in self.categories[tag]:
                    self.categories[tag].append(endpoint.id)
            
            logger.info(f"Stored endpoint: {endpoint.id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to store endpoint {endpoint.id}: {e}")
            return False
    
    async def get_endpoint(self, endpoint_id: str) -> Optional[ApiEndpoint]:
        """获取接口端点"""
        return self.endpoints.get(endpoint_id)
    
    async def search_endpoints(
        self, 
        query: str = None,
        method: HttpMethod = None,
        tags: List[str] = None,
        base_url: str = None
    ) -> List[ApiEndpoint]:
        """搜索接口端点"""
        results = []
        
        for endpoint in self.endpoints.values():
            # 方法过滤
            if method and endpoint.method != method:
                continue
                
            # 基础URL过滤
            if base_url and endpoint.base_url != base_url:
                continue
                
            # 标签过滤
            if tags:
                if not endpoint.tags or not any(tag in endpoint.tags for tag in tags):
                    continue
            
            # 文本搜索
            if query:
                searchable_text = f"{endpoint.name} {endpoint.description} {endpoint.path}".lower()
                if query.lower() not in searchable_text:
                    continue
            
            results.append(endpoint)
        
        return results
    
    async def get_endpoints_by_category(self, category: str) -> List[ApiEndpoint]:
        """根据分类获取端点"""
        endpoint_ids = self.categories.get(category, [])
        return [self.endpoints[eid] for eid in endpoint_ids if eid in self.endpoints]
    
    async def update_endpoint(self, endpoint: ApiEndpoint) -> bool:
        """更新接口端点"""
        if endpoint.id in self.endpoints:
            import time
            endpoint.updated_at = time.time()
            self.endpoints[endpoint.id] = endpoint
            logger.info(f"Updated endpoint: {endpoint.id}")
            return True
        return False
    
    async def delete_endpoint(self, endpoint_id: str) -> bool:
        """删除接口端点"""
        if endpoint_id in self.endpoints:
            endpoint = self.endpoints[endpoint_id]
            
            # 从分类中移除
            for tag in endpoint.tags or []:
                if tag in self.categories and endpoint_id in self.categories[tag]:
                    self.categories[tag].remove(endpoint_id)
            
            # 删除端点
            del self.endpoints[endpoint_id]
            logger.info(f"Deleted endpoint: {endpoint_id}")
            return True
        return False
    
    async def export_endpoints(self, format: str = 'json') -> str:
        """导出接口端点数据"""
        data = {
            'endpoints': [asdict(endpoint) for endpoint in self.endpoints.values()],
            'categories': self.categories
        }
        
        if format.lower() == 'json':
            return json.dumps(data, indent=2, ensure_ascii=False)
        elif format.lower() == 'yaml':
            return yaml.dump(data, default_flow_style=False, allow_unicode=True)
        else:
            raise ValueError(f"Unsupported export format: {format}")
    
    async def import_endpoints(self, data: str, format: str = 'json') -> int:
        """导入接口端点数据"""
        try:
            if format.lower() == 'json':
                import_data = json.loads(data)
            elif format.lower() == 'yaml':
                import_data = yaml.safe_load(data)
            else:
                raise ValueError(f"Unsupported import format: {format}")
            
            count = 0
            for endpoint_data in import_data.get('endpoints', []):
                # 重建Parameter和Response对象
                parameters = [Parameter(**p) for p in endpoint_data.get('parameters', [])]
                responses = [Response(**r) for r in endpoint_data.get('responses', [])]
                
                endpoint_data['parameters'] = parameters
                endpoint_data['responses'] = responses
                endpoint_data['method'] = HttpMethod(endpoint_data['method'])
                
                endpoint = ApiEndpoint(**endpoint_data)
                if await self.store_endpoint(endpoint):
                    count += 1
            
            # 导入分类
            if 'categories' in import_data:
                self.categories.update(import_data['categories'])
            
            logger.info(f"Imported {count} endpoints")
            return count
            
        except Exception as e:
            logger.error(f"Failed to import endpoints: {e}")
            return 0


# 全局实例
_metadata_extractor: Optional[InterfaceMetadataExtractor] = None
_metadata_storage: Optional[InterfaceMetadataStorage] = None


def get_metadata_extractor() -> InterfaceMetadataExtractor:
    """获取元数据提取器实例"""
    global _metadata_extractor
    if _metadata_extractor is None:
        _metadata_extractor = InterfaceMetadataExtractor()
    return _metadata_extractor


def get_metadata_storage() -> InterfaceMetadataStorage:
    """获取元数据存储实例"""
    global _metadata_storage
    if _metadata_storage is None:
        _metadata_storage = InterfaceMetadataStorage()
    return _metadata_storage