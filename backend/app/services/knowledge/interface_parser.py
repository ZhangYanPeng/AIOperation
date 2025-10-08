"""
接口文档解析器
支持Markdown格式接口文档的自动解析和结构化存储
"""
from typing import Dict, List, Any, Optional, Tuple
import re
import json
from dataclasses import dataclass, field
from enum import Enum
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


@dataclass
class Parameter:
    """参数定义"""
    name: str
    type: ParameterType
    required: bool
    description: str = ""
    example: str = ""
    default: Any = None
    enum_values: List[str] = field(default_factory=list)
    format: str = ""
    minimum: Optional[float] = None
    maximum: Optional[float] = None
    
    def to_dict(self) -> Dict[str, Any]:
        result = {
            "name": self.name,
            "type": self.type,
            "required": self.required,
            "description": self.description
        }
        
        if self.example:
            result["example"] = self.example
        if self.default is not None:
            result["default"] = self.default
        if self.enum_values:
            result["enum"] = self.enum_values
        if self.format:
            result["format"] = self.format
        if self.minimum is not None:
            result["minimum"] = self.minimum
        if self.maximum is not None:
            result["maximum"] = self.maximum
        
        return result


@dataclass
class ResponseSchema:
    """响应模式定义"""
    status_code: int
    description: str
    schema: Dict[str, Any] = field(default_factory=dict)
    examples: List[Dict[str, Any]] = field(default_factory=list)
    headers: Dict[str, str] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "status_code": self.status_code,
            "description": self.description,
            "schema": self.schema,
            "examples": self.examples,
            "headers": self.headers
        }


@dataclass
class InterfaceSpec:
    """接口规范"""
    name: str
    description: str
    service: str = ""
    path: str = ""
    method: HttpMethod = HttpMethod.GET
    auth_type: str = ""
    parameters: Dict[str, List[Parameter]] = field(default_factory=lambda: {
        "path": [],
        "query": [],
        "header": [],
        "body": []
    })
    responses: List[ResponseSchema] = field(default_factory=list)
    examples: List[Dict[str, Any]] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    deprecated: bool = False
    version: str = "1.0"
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "service": self.service,
            "path": self.path,
            "method": self.method,
            "auth_type": self.auth_type,
            "parameters": {
                param_type: [p.to_dict() for p in params]
                for param_type, params in self.parameters.items()
            },
            "responses": [r.to_dict() for r in self.responses],
            "examples": self.examples,
            "tags": self.tags,
            "deprecated": self.deprecated,
            "version": self.version
        }


class MarkdownInterfaceParser:
    """Markdown接口文档解析器"""
    
    def __init__(self):
        self.section_patterns = {
            "interface_info": r"##\s*接口信息",
            "description": r"##\s*(?:功能描述|接口描述)",
            "path_params": r"###\s*路径参数",
            "query_params": r"###\s*查询参数",
            "header_params": r"###\s*请求头参数",
            "body_params": r"###\s*(?:请求体参数|请求参数)",
            "responses": r"##\s*响应格式",
            "success_response": r"###\s*成功响应",
            "error_response": r"###\s*错误响应",
            "examples": r"##\s*(?:调用示例|使用示例)"
        }
        
        self.info_patterns = {
            "service": r"[\*\-]\s*\*\*服务名称\*\*\s*[:：]\s*(.+)",
            "path": r"[\*\-]\s*\*\*接口路径\*\*\s*[:：]\s*(.+)",
            "method": r"[\*\-]\s*\*\*请求方法\*\*\s*[:：]\s*(.+)",
            "auth": r"[\*\-]\s*\*\*认证方式\*\*\s*[:：]\s*(.+)"
        }
    
    def parse(self, markdown_content: str) -> InterfaceSpec:
        """解析Markdown接口文档"""
        lines = markdown_content.split('\n')
        
        # 提取接口名称（第一个一级标题）
        interface_name = self._extract_interface_name(lines)
        
        # 分段解析
        sections = self._split_into_sections(lines)
        
        # 创建接口规范对象
        interface_spec = InterfaceSpec(name=interface_name, description="")
        
        # 解析各个部分
        self._parse_interface_info(sections.get("interface_info", []), interface_spec)
        self._parse_description(sections.get("description", []), interface_spec)
        self._parse_parameters(sections, interface_spec)
        self._parse_responses(sections, interface_spec)
        self._parse_examples(sections.get("examples", []), interface_spec)
        
        return interface_spec
    
    def _extract_interface_name(self, lines: List[str]) -> str:
        """提取接口名称"""
        for line in lines:
            if line.startswith('# '):
                return line[2:].strip()
        return "未命名接口"
    
    def _split_into_sections(self, lines: List[str]) -> Dict[str, List[str]]:
        """将文档分割为不同部分"""
        sections = {}
        current_section = None
        current_lines = []
        
        for line in lines:
            # 检查是否是新的部分
            new_section = None
            for section_name, pattern in self.section_patterns.items():
                if re.match(pattern, line, re.IGNORECASE):
                    new_section = section_name
                    break
            
            if new_section:
                # 保存上一个部分
                if current_section:
                    sections[current_section] = current_lines
                
                # 开始新部分
                current_section = new_section
                current_lines = [line]
            else:
                current_lines.append(line)
        
        # 保存最后一个部分
        if current_section:
            sections[current_section] = current_lines
        
        return sections
    
    def _parse_interface_info(self, lines: List[str], spec: InterfaceSpec):
        """解析接口信息部分"""
        content = '\n'.join(lines)
        
        # 提取服务名称
        service_match = re.search(self.info_patterns["service"], content, re.IGNORECASE)
        if service_match:
            spec.service = service_match.group(1).strip()
        
        # 提取接口路径
        path_match = re.search(self.info_patterns["path"], content, re.IGNORECASE)
        if path_match:
            spec.path = path_match.group(1).strip()
        
        # 提取请求方法
        method_match = re.search(self.info_patterns["method"], content, re.IGNORECASE)
        if method_match:
            method_str = method_match.group(1).strip().upper()
            try:
                spec.method = HttpMethod(method_str)
            except ValueError:
                logger.warning(f"Unknown HTTP method: {method_str}")
        
        # 提取认证方式
        auth_match = re.search(self.info_patterns["auth"], content, re.IGNORECASE)
        if auth_match:
            spec.auth_type = auth_match.group(1).strip()
    
    def _parse_description(self, lines: List[str], spec: InterfaceSpec):
        """解析功能描述部分"""
        description_lines = []
        
        for line in lines[1:]:  # 跳过标题行
            line = line.strip()
            if line and not line.startswith('#'):
                description_lines.append(line)
        
        spec.description = '\n'.join(description_lines).strip()
    
    def _parse_parameters(self, sections: Dict[str, List[str]], spec: InterfaceSpec):
        """解析参数部分"""
        param_sections = {
            "path": sections.get("path_params", []),
            "query": sections.get("query_params", []),
            "header": sections.get("header_params", []),
            "body": sections.get("body_params", [])
        }
        
        for param_type, lines in param_sections.items():
            if lines:
                parameters = self._parse_parameter_table(lines)
                spec.parameters[param_type] = parameters
    
    def _parse_parameter_table(self, lines: List[str]) -> List[Parameter]:
        """解析参数表格"""
        parameters = []
        
        # 查找表格开始
        table_start = -1
        for i, line in enumerate(lines):
            if '|' in line and ('参数名' in line or 'name' in line.lower()):
                table_start = i
                break
        
        if table_start == -1:
            return parameters
        
        # 解析表格头
        header_line = lines[table_start]
        headers = [h.strip() for h in header_line.split('|') if h.strip()]
        
        # 查找各列的索引
        name_idx = self._find_column_index(headers, ['参数名', 'name', '名称'])
        type_idx = self._find_column_index(headers, ['类型', 'type'])
        required_idx = self._find_column_index(headers, ['必填', 'required', '必需'])
        desc_idx = self._find_column_index(headers, ['描述', 'description', '说明'])
        example_idx = self._find_column_index(headers, ['示例', 'example', '示例值'])
        
        # 解析数据行
        for line in lines[table_start + 2:]:  # 跳过表头和分隔行
            if not line.strip() or not '|' in line:
                continue
            
            cells = [cell.strip() for cell in line.split('|') if cell.strip()]
            
            if len(cells) < max(name_idx, type_idx, required_idx, desc_idx) + 1:
                continue
            
            try:
                param = Parameter(
                    name=cells[name_idx] if name_idx >= 0 else "",
                    type=self._parse_parameter_type(cells[type_idx] if type_idx >= 0 else "string"),
                    required=self._parse_required(cells[required_idx] if required_idx >= 0 else "false"),
                    description=cells[desc_idx] if desc_idx >= 0 else "",
                    example=cells[example_idx] if example_idx >= 0 and example_idx < len(cells) else ""
                )
                
                if param.name:  # 只添加有名称的参数
                    parameters.append(param)
                    
            except Exception as e:
                logger.warning(f"Failed to parse parameter from line: {line}", error=str(e))
        
        return parameters
    
    def _find_column_index(self, headers: List[str], possible_names: List[str]) -> int:
        """查找列索引"""
        for i, header in enumerate(headers):
            for name in possible_names:
                if name.lower() in header.lower():
                    return i
        return -1
    
    def _parse_parameter_type(self, type_str: str) -> ParameterType:
        """解析参数类型"""
        type_mapping = {
            "string": ParameterType.STRING,
            "str": ParameterType.STRING,
            "字符串": ParameterType.STRING,
            "integer": ParameterType.INTEGER,
            "int": ParameterType.INTEGER,
            "整数": ParameterType.INTEGER,
            "number": ParameterType.NUMBER,
            "float": ParameterType.NUMBER,
            "数字": ParameterType.NUMBER,
            "boolean": ParameterType.BOOLEAN,
            "bool": ParameterType.BOOLEAN,
            "布尔": ParameterType.BOOLEAN,
            "array": ParameterType.ARRAY,
            "list": ParameterType.ARRAY,
            "数组": ParameterType.ARRAY,
            "object": ParameterType.OBJECT,
            "obj": ParameterType.OBJECT,
            "对象": ParameterType.OBJECT,
            "file": ParameterType.FILE,
            "文件": ParameterType.FILE
        }
        
        type_lower = type_str.lower().strip()
        return type_mapping.get(type_lower, ParameterType.STRING)
    
    def _parse_required(self, required_str: str) -> bool:
        """解析是否必填"""
        required_lower = required_str.lower().strip()
        return required_lower in ['true', 'yes', '是', '必填', '必需', 'required']
    
    def _parse_responses(self, sections: Dict[str, List[str]], spec: InterfaceSpec):
        """解析响应部分"""
        # 解析成功响应
        success_lines = sections.get("success_response", [])
        if success_lines:
            success_response = self._parse_response_section(success_lines, 200, "成功响应")
            if success_response:
                spec.responses.append(success_response)
        
        # 解析错误响应
        error_lines = sections.get("error_response", [])
        if error_lines:
            error_response = self._parse_response_section(error_lines, 400, "错误响应")
            if error_response:
                spec.responses.append(error_response)
    
    def _parse_response_section(self, lines: List[str], default_status: int, description: str) -> Optional[ResponseSchema]:
        """解析响应部分"""
        json_content = self._extract_json_from_lines(lines)
        
        if json_content:
            try:
                schema = json.loads(json_content)
                return ResponseSchema(
                    status_code=default_status,
                    description=description,
                    schema=schema,
                    examples=[{"example": schema}]
                )
            except json.JSONDecodeError as e:
                logger.warning(f"Failed to parse JSON in response section", error=str(e))
        
        return None
    
    def _extract_json_from_lines(self, lines: List[str]) -> Optional[str]:
        """从行中提取JSON内容"""
        json_lines = []
        in_code_block = False
        
        for line in lines:
            if line.strip().startswith('```'):
                if 'json' in line.lower():
                    in_code_block = True
                    continue
                elif in_code_block:
                    break
            elif in_code_block:
                json_lines.append(line)
        
        if json_lines:
            return '\n'.join(json_lines)
        
        # 如果没有代码块，查找包含JSON的行
        for line in lines:
            if line.strip().startswith('{') and line.strip().endswith('}'):
                return line.strip()
        
        return None
    
    def _parse_examples(self, lines: List[str], spec: InterfaceSpec):
        """解析示例部分"""
        examples = []
        
        # 查找curl命令示例
        curl_examples = self._extract_curl_examples(lines)
        examples.extend(curl_examples)
        
        # 查找代码示例
        code_examples = self._extract_code_examples(lines)
        examples.extend(code_examples)
        
        spec.examples = examples
    
    def _extract_curl_examples(self, lines: List[str]) -> List[Dict[str, Any]]:
        """提取curl示例"""
        examples = []
        current_example = []
        in_code_block = False
        
        for line in lines:
            if line.strip().startswith('```'):
                if 'bash' in line.lower() or 'curl' in line.lower() or in_code_block:
                    if in_code_block and current_example:
                        # 结束当前示例
                        curl_command = '\n'.join(current_example)
                        if 'curl' in curl_command:
                            examples.append({
                                "type": "curl",
                                "command": curl_command.strip(),
                                "description": "cURL命令示例"
                            })
                        current_example = []
                    in_code_block = not in_code_block
                continue
            elif in_code_block:
                current_example.append(line)
            elif 'curl' in line.lower():
                # 单行curl命令
                examples.append({
                    "type": "curl",
                    "command": line.strip(),
                    "description": "cURL命令示例"
                })
        
        return examples
    
    def _extract_code_examples(self, lines: List[str]) -> List[Dict[str, Any]]:
        """提取代码示例"""
        examples = []
        current_example = []
        current_language = ""
        in_code_block = False
        
        for line in lines:
            if line.strip().startswith('```'):
                if in_code_block and current_example:
                    # 结束当前示例
                    code_content = '\n'.join(current_example)
                    examples.append({
                        "type": "code",
                        "language": current_language,
                        "code": code_content.strip(),
                        "description": f"{current_language}代码示例"
                    })
                    current_example = []
                    current_language = ""
                else:
                    # 开始新示例
                    lang_match = re.search(r'```(\w+)', line)
                    if lang_match:
                        current_language = lang_match.group(1)
                
                in_code_block = not in_code_block
                continue
            elif in_code_block:
                current_example.append(line)
        
        return examples
    
    def validate_spec(self, spec: InterfaceSpec) -> Dict[str, Any]:
        """验证接口规范"""
        validation_result = {
            "valid": True,
            "errors": [],
            "warnings": []
        }
        
        # 检查必需字段
        if not spec.name.strip():
            validation_result["valid"] = False
            validation_result["errors"].append("接口名称不能为空")
        
        if not spec.path.strip():
            validation_result["warnings"].append("接口路径为空")
        
        # 检查路径参数
        if spec.path:
            path_params_in_url = re.findall(r'\{(\w+)\}', spec.path)
            defined_path_params = [p.name for p in spec.parameters.get("path", [])]
            
            for param in path_params_in_url:
                if param not in defined_path_params:
                    validation_result["warnings"].append(f"路径参数 {param} 未在参数列表中定义")
        
        # 检查参数定义
        for param_type, params in spec.parameters.items():
            for param in params:
                if not param.name.strip():
                    validation_result["errors"].append(f"{param_type}参数名称不能为空")
                    validation_result["valid"] = False
        
        # 检查响应定义
        if not spec.responses:
            validation_result["warnings"].append("未定义响应格式")
        
        return validation_result
    
    def generate_openapi_spec(self, spec: InterfaceSpec) -> Dict[str, Any]:
        """生成OpenAPI规范"""
        openapi_spec = {
            "openapi": "3.0.3",
            "info": {
                "title": spec.name,
                "description": spec.description,
                "version": spec.version
            },
            "paths": {
                spec.path: {
                    spec.method.lower(): {
                        "summary": spec.name,
                        "description": spec.description,
                        "tags": spec.tags,
                        "deprecated": spec.deprecated,
                        "parameters": [],
                        "responses": {}
                    }
                }
            }
        }
        
        operation = openapi_spec["paths"][spec.path][spec.method.lower()]
        
        # 添加参数
        for param_type in ["path", "query", "header"]:
            for param in spec.parameters.get(param_type, []):
                param_def = {
                    "name": param.name,
                    "in": param_type,
                    "required": param.required,
                    "description": param.description,
                    "schema": {"type": param.type}
                }
                
                if param.example:
                    param_def["example"] = param.example
                if param.default is not None:
                    param_def["schema"]["default"] = param.default
                
                operation["parameters"].append(param_def)
        
        # 添加请求体
        body_params = spec.parameters.get("body", [])
        if body_params:
            properties = {}
            required = []
            
            for param in body_params:
                properties[param.name] = {
                    "type": param.type,
                    "description": param.description
                }
                
                if param.example:
                    properties[param.name]["example"] = param.example
                
                if param.required:
                    required.append(param.name)
            
            operation["requestBody"] = {
                "required": bool(required),
                "content": {
                    "application/json": {
                        "schema": {
                            "type": "object",
                            "properties": properties,
                            "required": required
                        }
                    }
                }
            }
        
        # 添加响应
        for response in spec.responses:
            operation["responses"][str(response.status_code)] = {
                "description": response.description,
                "content": {
                    "application/json": {
                        "schema": response.schema
                    }
                }
            }
        
        return openapi_spec


# 全局解析器实例
_parser: Optional[MarkdownInterfaceParser] = None


def get_interface_parser() -> MarkdownInterfaceParser:
    """获取接口解析器实例"""
    global _parser
    if _parser is None:
        _parser = MarkdownInterfaceParser()
    return _parser


def parse_interface_document(markdown_content: str) -> InterfaceSpec:
    """解析接口文档"""
    parser = get_interface_parser()
    return parser.parse(markdown_content)


def validate_interface_spec(spec: InterfaceSpec) -> Dict[str, Any]:
    """验证接口规范"""
    parser = get_interface_parser()
    return parser.validate_spec(spec)