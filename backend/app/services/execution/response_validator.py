"""
结果验证和转换器
支持响应格式检查和数据提取
"""
import re
import json
import xml.etree.ElementTree as ET
from typing import Dict, List, Any, Optional, Union, Tuple
from dataclasses import dataclass
from enum import Enum
import jsonschema
from app.services.execution.interface_metadata import ApiEndpoint, Response
from app.services.execution.request_executor import HttpResponse, ExecutionResult
from app.core.logging import get_logger

logger = get_logger(__name__)


class ValidationLevel(str, Enum):
    """验证级别"""
    STRICT = "strict"  # 严格验证
    NORMAL = "normal"  # 正常验证
    LOOSE = "loose"  # 宽松验证
    SKIP = "skip"  # 跳过验证


class DataExtractionStrategy(str, Enum):
    """数据提取策略"""
    JSON_PATH = "json_path"  # JSONPath表达式
    REGEX = "regex"  # 正则表达式
    XML_XPATH = "xml_xpath"  # XPath表达式
    CSS_SELECTOR = "css_selector"  # CSS选择器
    CUSTOM = "custom"  # 自定义提取器


@dataclass
class ValidationRule:
    """验证规则"""
    name: str
    description: str
    rule_type: str  # status_code, content_type, schema, regex, custom
    expected_value: Any
    validation_level: ValidationLevel = ValidationLevel.NORMAL
    error_message: Optional[str] = None


@dataclass
class ExtractionRule:
    """提取规则"""
    name: str
    description: str
    strategy: DataExtractionStrategy
    expression: str  # 提取表达式
    data_type: str = "string"  # string, int, float, bool, array, object
    required: bool = False
    default_value: Any = None
    post_process: Optional[str] = None  # 后处理函数名


@dataclass
class ValidationResult:
    """验证结果"""
    passed: bool
    errors: List[str]
    warnings: List[str]
    score: float  # 验证得分 0-1
    details: Dict[str, Any]


@dataclass
class ExtractionResult:
    """提取结果"""
    success: bool
    extracted_data: Dict[str, Any]
    errors: List[str]
    partial_data: Dict[str, Any]  # 部分提取成功的数据


@dataclass
class ProcessedResponse:
    """处理后的响应"""
    original_response: HttpResponse
    validation_result: ValidationResult
    extraction_result: ExtractionResult
    summary: Dict[str, Any]
    processed_at: float


class ResponseValidator:
    """响应验证器"""
    
    def __init__(self):
        self.built_in_validators = {
            'status_code': self._validate_status_code,
            'content_type': self._validate_content_type,
            'schema': self._validate_schema,
            'regex': self._validate_regex,
            'size': self._validate_size,
            'encoding': self._validate_encoding
        }
    
    async def validate_response(
        self,
        response: HttpResponse,
        endpoint: ApiEndpoint,
        validation_rules: Optional[List[ValidationRule]] = None,
        validation_level: ValidationLevel = ValidationLevel.NORMAL
    ) -> ValidationResult:
        """验证响应"""
        try:
            errors = []
            warnings = []
            details = {}
            
            # 1. 基础验证
            basic_validation = await self._basic_validation(response, endpoint)
            errors.extend(basic_validation['errors'])
            warnings.extend(basic_validation['warnings'])
            details.update(basic_validation['details'])
            
            # 2. 自定义验证规则
            if validation_rules:
                for rule in validation_rules:
                    if rule.validation_level.value <= validation_level.value:
                        rule_result = await self._apply_validation_rule(response, rule)
                        if not rule_result['passed']:
                            if rule.validation_level == ValidationLevel.STRICT:
                                errors.extend(rule_result['errors'])
                            else:
                                warnings.extend(rule_result['errors'])
                        details[rule.name] = rule_result
            
            # 3. Schema验证（如果有）
            schema_validation = await self._validate_response_schema(response, endpoint)
            if schema_validation:
                errors.extend(schema_validation['errors'])
                warnings.extend(schema_validation['warnings'])
                details['schema_validation'] = schema_validation
            
            # 4. 计算验证得分
            score = self._calculate_validation_score(errors, warnings, details)
            
            # 5. 构建验证结果
            validation_result = ValidationResult(
                passed=len(errors) == 0,
                errors=errors,
                warnings=warnings,
                score=score,
                details=details
            )
            
            logger.info(f"Response validation completed: passed={validation_result.passed}, score={score:.2f}")
            return validation_result
            
        except Exception as e:
            logger.error(f"Response validation failed: {e}")
            return ValidationResult(
                passed=False,
                errors=[f"Validation failed: {str(e)}"],
                warnings=[],
                score=0.0,
                details={}
            )
    
    async def _basic_validation(self, response: HttpResponse, endpoint: ApiEndpoint) -> Dict[str, Any]:
        """基础验证"""
        errors = []
        warnings = []
        details = {}
        
        # 状态码验证
        expected_status_codes = set()
        for resp_def in endpoint.responses:
            expected_status_codes.add(resp_def.status_code)
        
        if expected_status_codes and response.status_code not in expected_status_codes:
            if response.status_code >= 400:
                errors.append(f"Unexpected error status code: {response.status_code}")
            else:
                warnings.append(f"Unexpected status code: {response.status_code}, expected: {list(expected_status_codes)}")
        
        details['status_code_check'] = {
            'actual': response.status_code,
            'expected': list(expected_status_codes),
            'passed': response.status_code in expected_status_codes or not expected_status_codes
        }
        
        # 内容类型验证
        content_type = response.headers.get('content-type', '').lower()
        expected_content_types = set()
        for resp_def in endpoint.responses:
            if resp_def.status_code == response.status_code:
                expected_content_types.add(resp_def.content_type.lower())
        
        if expected_content_types:
            content_type_match = any(expected in content_type for expected in expected_content_types)
            if not content_type_match:
                warnings.append(f"Unexpected content type: {content_type}, expected: {list(expected_content_types)}")
        
        details['content_type_check'] = {
            'actual': content_type,
            'expected': list(expected_content_types),
            'passed': not expected_content_types or content_type_match
        }
        
        # 响应大小检查
        content_length = len(response.content.encode('utf-8')) if isinstance(response.content, str) else len(response.content)
        details['response_size'] = {
            'bytes': content_length,
            'human_readable': self._format_size(content_length)
        }
        
        # 响应时间检查
        if response.elapsed_time > 30:  # 30秒超时警告
            warnings.append(f"Slow response time: {response.elapsed_time:.2f}s")
        
        details['response_time'] = {
            'elapsed': response.elapsed_time,
            'acceptable': response.elapsed_time <= 30
        }
        
        return {
            'errors': errors,
            'warnings': warnings,
            'details': details
        }
    
    async def _apply_validation_rule(self, response: HttpResponse, rule: ValidationRule) -> Dict[str, Any]:
        """应用验证规则"""
        try:
            if rule.rule_type in self.built_in_validators:
                validator = self.built_in_validators[rule.rule_type]
                return await validator(response, rule)
            else:
                return {
                    'passed': False,
                    'errors': [f"Unknown validation rule type: {rule.rule_type}"]
                }
        except Exception as e:
            return {
                'passed': False,
                'errors': [f"Validation rule '{rule.name}' failed: {str(e)}"]
            }
    
    async def _validate_status_code(self, response: HttpResponse, rule: ValidationRule) -> Dict[str, Any]:
        """验证状态码"""
        expected = rule.expected_value
        actual = response.status_code
        
        if isinstance(expected, list):
            passed = actual in expected
        elif isinstance(expected, dict):
            # 支持范围检查，如 {"min": 200, "max": 299}
            min_code = expected.get('min', 0)
            max_code = expected.get('max', 999)
            passed = min_code <= actual <= max_code
        else:
            passed = actual == expected
        
        return {
            'passed': passed,
            'errors': [] if passed else [rule.error_message or f"Status code mismatch: expected {expected}, got {actual}"],
            'actual': actual,
            'expected': expected
        }
    
    async def _validate_content_type(self, response: HttpResponse, rule: ValidationRule) -> Dict[str, Any]:
        """验证内容类型"""
        expected = rule.expected_value.lower()
        actual = response.headers.get('content-type', '').lower()
        
        passed = expected in actual
        
        return {
            'passed': passed,
            'errors': [] if passed else [rule.error_message or f"Content type mismatch: expected {expected}, got {actual}"],
            'actual': actual,
            'expected': expected
        }
    
    async def _validate_schema(self, response: HttpResponse, rule: ValidationRule) -> Dict[str, Any]:
        """验证JSON Schema"""
        try:
            if not response.json_data:
                return {
                    'passed': False,
                    'errors': ["Response is not valid JSON for schema validation"]
                }
            
            schema = rule.expected_value
            jsonschema.validate(response.json_data, schema)
            
            return {
                'passed': True,
                'errors': []
            }
            
        except jsonschema.ValidationError as e:
            return {
                'passed': False,
                'errors': [f"Schema validation failed: {e.message}"]
            }
        except Exception as e:
            return {
                'passed': False,
                'errors': [f"Schema validation error: {str(e)}"]
            }
    
    async def _validate_regex(self, response: HttpResponse, rule: ValidationRule) -> Dict[str, Any]:
        """验证正则表达式"""
        pattern = rule.expected_value
        content = response.content
        
        if isinstance(content, bytes):
            content = content.decode('utf-8', errors='ignore')
        
        match = re.search(pattern, content)
        passed = match is not None
        
        return {
            'passed': passed,
            'errors': [] if passed else [rule.error_message or f"Regex pattern not found: {pattern}"],
            'match': match.group() if match else None
        }
    
    async def _validate_size(self, response: HttpResponse, rule: ValidationRule) -> Dict[str, Any]:
        """验证响应大小"""
        expected = rule.expected_value
        actual = len(response.content.encode('utf-8')) if isinstance(response.content, str) else len(response.content)
        
        if isinstance(expected, dict):
            min_size = expected.get('min', 0)
            max_size = expected.get('max', float('inf'))
            passed = min_size <= actual <= max_size
            error_msg = f"Response size {actual} not in range [{min_size}, {max_size}]"
        else:
            passed = actual == expected
            error_msg = f"Response size mismatch: expected {expected}, got {actual}"
        
        return {
            'passed': passed,
            'errors': [] if passed else [rule.error_message or error_msg],
            'actual': actual,
            'expected': expected
        }
    
    async def _validate_encoding(self, response: HttpResponse, rule: ValidationRule) -> Dict[str, Any]:
        """验证编码"""
        expected = rule.expected_value.lower()
        actual = response.encoding.lower()
        
        passed = expected == actual
        
        return {
            'passed': passed,
            'errors': [] if passed else [rule.error_message or f"Encoding mismatch: expected {expected}, got {actual}"],
            'actual': actual,
            'expected': expected
        }
    
    async def _validate_response_schema(self, response: HttpResponse, endpoint: ApiEndpoint) -> Optional[Dict[str, Any]]:
        """验证响应Schema"""
        if not response.json_data:
            return None
        
        # 查找对应状态码的响应定义
        response_def = None
        for resp_def in endpoint.responses:
            if resp_def.status_code == response.status_code:
                response_def = resp_def
                break
        
        if not response_def or not response_def.schema:
            return None
        
        try:
            jsonschema.validate(response.json_data, response_def.schema)
            return {
                'errors': [],
                'warnings': [],
                'passed': True
            }
        except jsonschema.ValidationError as e:
            return {
                'errors': [f"Response schema validation failed: {e.message}"],
                'warnings': [],
                'passed': False
            }
    
    def _calculate_validation_score(self, errors: List[str], warnings: List[str], details: Dict[str, Any]) -> float:
        """计算验证得分"""
        # 基础分数
        base_score = 1.0
        
        # 错误扣分
        error_penalty = len(errors) * 0.2
        warning_penalty = len(warnings) * 0.05
        
        # 计算最终得分
        final_score = max(0.0, base_score - error_penalty - warning_penalty)
        
        return final_score
    
    def _format_size(self, size_bytes: int) -> str:
        """格式化文件大小"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.1f} TB"


class DataExtractor:
    """数据提取器"""
    
    def __init__(self):
        self.extractors = {
            DataExtractionStrategy.JSON_PATH: self._extract_json_path,
            DataExtractionStrategy.REGEX: self._extract_regex,
            DataExtractionStrategy.XML_XPATH: self._extract_xml_xpath,
            DataExtractionStrategy.CSS_SELECTOR: self._extract_css_selector
        }
        
        self.post_processors = {
            'to_int': lambda x: int(x) if x is not None else None,
            'to_float': lambda x: float(x) if x is not None else None,
            'to_bool': lambda x: str(x).lower() in ['true', '1', 'yes', 'on'] if x is not None else None,
            'strip': lambda x: x.strip() if isinstance(x, str) else x,
            'upper': lambda x: x.upper() if isinstance(x, str) else x,
            'lower': lambda x: x.lower() if isinstance(x, str) else x
        }
    
    async def extract_data(
        self,
        response: HttpResponse,
        extraction_rules: List[ExtractionRule]
    ) -> ExtractionResult:
        """提取数据"""
        try:
            extracted_data = {}
            partial_data = {}
            errors = []
            
            for rule in extraction_rules:
                try:
                    value = await self._extract_single_value(response, rule)
                    
                    if value is not None:
                        # 类型转换
                        converted_value = self._convert_data_type(value, rule.data_type)
                        
                        # 后处理
                        if rule.post_process and rule.post_process in self.post_processors:
                            processor = self.post_processors[rule.post_process]
                            converted_value = processor(converted_value)
                        
                        extracted_data[rule.name] = converted_value
                        partial_data[rule.name] = converted_value
                        
                    elif rule.default_value is not None:
                        extracted_data[rule.name] = rule.default_value
                        partial_data[rule.name] = rule.default_value
                        
                    elif rule.required:
                        errors.append(f"Required field '{rule.name}' not found")
                        
                except Exception as e:
                    error_msg = f"Failed to extract '{rule.name}': {str(e)}"
                    errors.append(error_msg)
                    
                    if rule.default_value is not None:
                        partial_data[rule.name] = rule.default_value
            
            # 判断提取是否成功
            success = len(errors) == 0
            
            extraction_result = ExtractionResult(
                success=success,
                extracted_data=extracted_data,
                errors=errors,
                partial_data=partial_data
            )
            
            logger.info(f"Data extraction completed: success={success}, extracted={len(extracted_data)} fields")
            return extraction_result
            
        except Exception as e:
            logger.error(f"Data extraction failed: {e}")
            return ExtractionResult(
                success=False,
                extracted_data={},
                errors=[f"Extraction failed: {str(e)}"],
                partial_data={}
            )
    
    async def _extract_single_value(self, response: HttpResponse, rule: ExtractionRule) -> Any:
        """提取单个值"""
        if rule.strategy in self.extractors:
            extractor = self.extractors[rule.strategy]
            return await extractor(response, rule)
        else:
            raise ValueError(f"Unknown extraction strategy: {rule.strategy}")
    
    async def _extract_json_path(self, response: HttpResponse, rule: ExtractionRule) -> Any:
        """使用JSONPath提取数据"""
        if not response.json_data:
            return None
        
        try:
            # 简化的JSONPath实现
            path = rule.expression
            data = response.json_data
            
            # 处理简单的路径，如 "data.items[0].name"
            if path.startswith('$.'):
                path = path[2:]  # 移除 $. 前缀
            
            # 分割路径
            parts = self._parse_json_path(path)
            
            # 遍历路径
            current = data
            for part in parts:
                if isinstance(current, dict):
                    if part in current:
                        current = current[part]
                    else:
                        return None
                elif isinstance(current, list):
                    try:
                        index = int(part)
                        if 0 <= index < len(current):
                            current = current[index]
                        else:
                            return None
                    except ValueError:
                        return None
                else:
                    return None
            
            return current
            
        except Exception as e:
            logger.error(f"JSONPath extraction failed: {e}")
            return None
    
    def _parse_json_path(self, path: str) -> List[str]:
        """解析JSONPath"""
        parts = []
        current = ""
        in_bracket = False
        
        i = 0
        while i < len(path):
            char = path[i]
            
            if char == '[':
                if current:
                    parts.append(current)
                    current = ""
                in_bracket = True
            elif char == ']':
                if current:
                    parts.append(current)
                    current = ""
                in_bracket = False
            elif char == '.' and not in_bracket:
                if current:
                    parts.append(current)
                    current = ""
            else:
                current += char
            
            i += 1
        
        if current:
            parts.append(current)
        
        return parts
    
    async def _extract_regex(self, response: HttpResponse, rule: ExtractionRule) -> Any:
        """使用正则表达式提取数据"""
        content = response.content
        if isinstance(content, bytes):
            content = content.decode('utf-8', errors='ignore')
        
        try:
            pattern = rule.expression
            match = re.search(pattern, content)
            
            if match:
                # 如果有捕获组，返回第一个捕获组
                if match.groups():
                    return match.group(1)
                else:
                    return match.group(0)
            
            return None
            
        except Exception as e:
            logger.error(f"Regex extraction failed: {e}")
            return None
    
    async def _extract_xml_xpath(self, response: HttpResponse, rule: ExtractionRule) -> Any:
        """使用XPath提取XML数据"""
        content = response.content
        if isinstance(content, bytes):
            content = content.decode('utf-8', errors='ignore')
        
        try:
            root = ET.fromstring(content)
            
            # 简化的XPath实现
            xpath = rule.expression
            
            # 处理简单的XPath，如 "//item/@name" 或 "//item/text()"
            if xpath.startswith('//'):
                tag_path = xpath[2:]
                if '/@' in tag_path:
                    # 属性查询
                    tag, attr = tag_path.split('/@')
                    elements = root.findall(f".//{tag}")
                    if elements:
                        return elements[0].get(attr)
                elif '/text()' in tag_path:
                    # 文本查询
                    tag = tag_path.replace('/text()', '')
                    elements = root.findall(f".//{tag}")
                    if elements:
                        return elements[0].text
                else:
                    # 元素查询
                    elements = root.findall(f".//{tag_path}")
                    if elements:
                        return ET.tostring(elements[0], encoding='unicode')
            
            return None
            
        except Exception as e:
            logger.error(f"XPath extraction failed: {e}")
            return None
    
    async def _extract_css_selector(self, response: HttpResponse, rule: ExtractionRule) -> Any:
        """使用CSS选择器提取HTML数据"""
        # 这里需要BeautifulSoup库，简化实现
        try:
            from bs4 import BeautifulSoup
            
            content = response.content
            if isinstance(content, bytes):
                content = content.decode('utf-8', errors='ignore')
            
            soup = BeautifulSoup(content, 'html.parser')
            
            # 使用CSS选择器
            selector = rule.expression
            elements = soup.select(selector)
            
            if elements:
                # 返回第一个匹配元素的文本
                return elements[0].get_text().strip()
            
            return None
            
        except ImportError:
            logger.warning("BeautifulSoup not available for CSS selector extraction")
            return None
        except Exception as e:
            logger.error(f"CSS selector extraction failed: {e}")
            return None
    
    def _convert_data_type(self, value: Any, data_type: str) -> Any:
        """转换数据类型"""
        if value is None:
            return None
        
        try:
            if data_type == "string":
                return str(value)
            elif data_type == "int":
                return int(value)
            elif data_type == "float":
                return float(value)
            elif data_type == "bool":
                if isinstance(value, bool):
                    return value
                elif isinstance(value, str):
                    return value.lower() in ['true', '1', 'yes', 'on']
                else:
                    return bool(value)
            elif data_type == "array":
                if isinstance(value, list):
                    return value
                elif isinstance(value, str):
                    # 尝试解析JSON数组
                    try:
                        parsed = json.loads(value)
                        if isinstance(parsed, list):
                            return parsed
                    except:
                        pass
                return [value]
            elif data_type == "object":
                if isinstance(value, dict):
                    return value
                elif isinstance(value, str):
                    # 尝试解析JSON对象
                    try:
                        parsed = json.loads(value)
                        if isinstance(parsed, dict):
                            return parsed
                    except:
                        pass
                return {"value": value}
            else:
                return value
                
        except (ValueError, TypeError):
            logger.warning(f"Failed to convert value '{value}' to type '{data_type}'")
            return value


class ResponseProcessor:
    """响应处理器"""
    
    def __init__(self):
        self.validator = ResponseValidator()
        self.extractor = DataExtractor()
    
    async def process_response(
        self,
        response: HttpResponse,
        endpoint: ApiEndpoint,
        validation_rules: Optional[List[ValidationRule]] = None,
        extraction_rules: Optional[List[ExtractionRule]] = None,
        validation_level: ValidationLevel = ValidationLevel.NORMAL
    ) -> ProcessedResponse:
        """处理响应"""
        try:
            import time
            
            # 1. 验证响应
            validation_result = await self.validator.validate_response(
                response, endpoint, validation_rules, validation_level
            )
            
            # 2. 提取数据
            extraction_result = ExtractionResult(
                success=True,
                extracted_data={},
                errors=[],
                partial_data={}
            )
            
            if extraction_rules:
                extraction_result = await self.extractor.extract_data(response, extraction_rules)
            
            # 3. 生成摘要
            summary = {
                'status_code': response.status_code,
                'success': validation_result.passed and extraction_result.success,
                'validation_score': validation_result.score,
                'extracted_fields_count': len(extraction_result.extracted_data),
                'total_errors': len(validation_result.errors) + len(extraction_result.errors),
                'total_warnings': len(validation_result.warnings),
                'response_size': len(response.content.encode('utf-8')) if isinstance(response.content, str) else len(response.content),
                'response_time': response.elapsed_time
            }
            
            # 4. 构建处理结果
            processed_response = ProcessedResponse(
                original_response=response,
                validation_result=validation_result,
                extraction_result=extraction_result,
                summary=summary,
                processed_at=time.time()
            )
            
            logger.info(f"Response processed: success={summary['success']}, score={validation_result.score:.2f}")
            return processed_response
            
        except Exception as e:
            logger.error(f"Response processing failed: {e}")
            # 返回基本的处理结果
            return ProcessedResponse(
                original_response=response,
                validation_result=ValidationResult(
                    passed=False,
                    errors=[f"Processing failed: {str(e)}"],
                    warnings=[],
                    score=0.0,
                    details={}
                ),
                extraction_result=ExtractionResult(
                    success=False,
                    extracted_data={},
                    errors=[f"Processing failed: {str(e)}"],
                    partial_data={}
                ),
                summary={'success': False, 'error': str(e)},
                processed_at=time.time()
            )


# 全局实例
_response_processor: Optional[ResponseProcessor] = None


def get_response_processor() -> ResponseProcessor:
    """获取响应处理器实例"""
    global _response_processor
    if _response_processor is None:
        _response_processor = ResponseProcessor()
    return _response_processor