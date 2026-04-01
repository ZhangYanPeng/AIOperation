"""
接口知识库服务
集成知识库服务，支持接口文档检索和规范提取
"""
from typing import Dict, List, Any, Optional
import os
from pathlib import Path

from app.services.knowledge.interface_parser import parse_interface_document, InterfaceSpec
from app.services.knowledge.knowledge_management import get_knowledge_management_service, KnowledgeCategory
from app.core.logging import get_logger

logger = get_logger(__name__)


class InterfaceKnowledgeService:
    """接口知识库服务"""
    
    def __init__(self):
        self.knowledge_service = get_knowledge_management_service()
        self.interface_cache = {}
        self.loaded_documents = set()
        
    async def initialize(self):
        """初始化服务，加载接口文档"""
        try:
            # 加载网管系统接口文档
            await self._load_network_management_interfaces()
            logger.info("Interface knowledge service initialized")
        except Exception as e:
            logger.error("Failed to initialize interface knowledge service", error=str(e))
    
    async def _load_network_management_interfaces(self):
        """加载网管系统接口文档"""
        # 获取接口文档路径
        base_path = Path(__file__).parent.parent.parent.parent.parent
        interface_doc_path = base_path / "knowledge_base" / "interfaces" / "network_management_api.md"
        
        if not interface_doc_path.exists():
            logger.warning("Network management API document not found", path=str(interface_doc_path))
            return
        
        try:
            # 读取文档内容
            with open(interface_doc_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 解析接口文档
            interface_specs = parse_interface_document(content)
            
            # 存储到知识库
            for spec in interface_specs:
                await self._store_interface_spec(spec)
            
            self.loaded_documents.add("network_management_api.md")
            logger.info("Network management interfaces loaded", count=len(interface_specs))
            
        except Exception as e:
            logger.error("Failed to load network management interfaces", error=str(e))
    
    async def _store_interface_spec(self, spec: InterfaceSpec):
        """存储接口规范到知识库"""
        try:
            # 生成接口文档内容
            doc_content = self._generate_interface_document(spec)
            
            # 创建知识条目
            item_id = self.knowledge_service.create_knowledge_item(
                title=spec.name,
                content=doc_content,
                category=KnowledgeCategory.INTERFACES,
                subcategory="network_management",
                tags=["api", "network", "interface"] + spec.tags,
                metadata={
                    "interface_spec": spec.to_dict(),
                    "http_method": spec.method,
                    "api_path": spec.path,
                    "version": spec.version
                }
            )
            
            # 缓存接口规范
            self.interface_cache[spec.name] = {
                "spec": spec,
                "knowledge_item_id": item_id
            }
            
            logger.debug("Interface spec stored", name=spec.name, item_id=item_id)
            
        except Exception as e:
            logger.error("Failed to store interface spec", name=spec.name, error=str(e))
    
    def _generate_interface_document(self, spec: InterfaceSpec) -> str:
        """生成接口文档内容"""
        doc_parts = []
        
        doc_parts.append(f"# {spec.name}")
        doc_parts.append("")
        
        if spec.description:
            doc_parts.append(f"**描述**: {spec.description}")
            doc_parts.append("")
        
        # 基本信息
        doc_parts.append("## 基本信息")
        doc_parts.append(f"- **HTTP方法**: {spec.method}")
        doc_parts.append(f"- **接口路径**: {spec.path}")
        if spec.auth_type:
            doc_parts.append(f"- **认证方式**: {spec.auth_type}")
        doc_parts.append("")
        
        # 参数信息
        for param_type in ["path", "query", "body"]:
            params = spec.parameters.get(param_type, [])
            if params:
                type_name = {"path": "路径参数", "query": "查询参数", "body": "请求体参数"}[param_type]
                doc_parts.append(f"## {type_name}")
                
                for param in params:
                    required_text = "必需" if param.required else "可选"
                    doc_parts.append(f"- **{param.name}** ({param.type}, {required_text}): {param.description}")
                    
                    if param.default is not None:
                        doc_parts.append(f"  - 默认值: {param.default}")
                    if param.example:
                        doc_parts.append(f"  - 示例: {param.example}")
                
                doc_parts.append("")
        
        # 响应信息
        if spec.responses:
            doc_parts.append("## 响应格式")
            for response in spec.responses:
                doc_parts.append(f"### {response.status_code} - {response.description}")
                if response.examples:
                    doc_parts.append("```json")
                    doc_parts.append(str(response.examples[0]))
                    doc_parts.append("```")
                doc_parts.append("")
        
        # 使用示例
        if spec.examples:
            doc_parts.append("## 使用示例")
            for example in spec.examples:
                if example.get("type") == "curl":
                    doc_parts.append("```bash")
                    doc_parts.append(example.get("command", ""))
                    doc_parts.append("```")
                elif example.get("type") == "json":
                    doc_parts.append("```json")
                    doc_parts.append(example.get("content", ""))
                    doc_parts.append("```")
                doc_parts.append("")
        
        return "\n".join(doc_parts)
    
    async def search_interfaces(
        self, 
        query: Optional[str] = None,
        method: Optional[str] = None,
        category: Optional[str] = None,
        tags: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """搜索接口"""
        try:
            # 从知识库搜索
            knowledge_items = self.knowledge_service.search_knowledge(
                query=query,
                category=KnowledgeCategory.INTERFACES if not category else category,
                tags=tags
            )
            
            results = []
            for item in knowledge_items:
                interface_spec_data = item.metadata.get("interface_spec", {})
                
                # 应用方法过滤
                if method and interface_spec_data.get("method") != method.upper():
                    continue
                
                result = {
                    "name": item.title,
                    "description": interface_spec_data.get("description", ""),
                    "method": interface_spec_data.get("method", ""),
                    "path": interface_spec_data.get("path", ""),
                    "tags": item.tags,
                    "knowledge_item_id": item.id,
                    "interface_spec": interface_spec_data
                }
                
                results.append(result)
            
            logger.info("Interface search completed", query=query, results_count=len(results))
            return results
            
        except Exception as e:
            logger.error("Interface search failed", error=str(e))
            return []
    
    async def get_interface_spec(self, interface_name: str) -> Optional[InterfaceSpec]:
        """获取接口规范"""
        try:
            # 先从缓存获取
            if interface_name in self.interface_cache:
                return self.interface_cache[interface_name]["spec"]
            
            # 从知识库搜索
            results = await self.search_interfaces(query=interface_name)
            
            for result in results:
                if result["name"] == interface_name:
                    spec_data = result["interface_spec"]
                    
                    # 重建InterfaceSpec对象
                    spec = InterfaceSpec(
                        name=spec_data.get("name", ""),
                        description=spec_data.get("description", ""),
                        service=spec_data.get("service", ""),
                        path=spec_data.get("path", ""),
                        method=spec_data.get("method", "GET"),
                        auth_type=spec_data.get("auth_type", ""),
                        parameters=spec_data.get("parameters", {}),
                        responses=spec_data.get("responses", []),
                        examples=spec_data.get("examples", []),
                        tags=spec_data.get("tags", []),
                        deprecated=spec_data.get("deprecated", False),
                        version=spec_data.get("version", "1.0")
                    )
                    
                    # 缓存结果
                    self.interface_cache[interface_name] = {
                        "spec": spec,
                        "knowledge_item_id": result["knowledge_item_id"]
                    }
                    
                    return spec
            
            logger.warning("Interface spec not found", interface_name=interface_name)
            return None
            
        except Exception as e:
            logger.error("Failed to get interface spec", interface_name=interface_name, error=str(e))
            return None
    
    async def get_interface_by_keywords(self, keywords: List[str]) -> List[InterfaceSpec]:
        """根据关键词获取相关接口"""
        try:
            results = await self.search_interfaces(tags=keywords)
            
            specs = []
            for result in results:
                spec = await self.get_interface_spec(result["name"])
                if spec:
                    specs.append(spec)
            
            return specs
            
        except Exception as e:
            logger.error("Failed to get interfaces by keywords", keywords=keywords, error=str(e))
            return []
    
    async def suggest_interfaces_for_problem(self, problem_description: str) -> List[Dict[str, Any]]:
        """根据问题描述推荐相关接口"""
        try:
            # 提取问题关键词
            keywords = self._extract_problem_keywords(problem_description)
            
            # 搜索相关接口
            suggested_interfaces = []
            
            for keyword in keywords:
                results = await self.search_interfaces(query=keyword)
                
                for result in results:
                    if result not in suggested_interfaces:
                        # 计算相关性得分
                        relevance_score = self._calculate_relevance_score(
                            problem_description, 
                            result["name"], 
                            result["description"],
                            result["tags"]
                        )
                        
                        result["relevance_score"] = relevance_score
                        suggested_interfaces.append(result)
            
            # 按相关性排序
            suggested_interfaces.sort(key=lambda x: x["relevance_score"], reverse=True)
            
            # 返回前5个最相关的接口
            return suggested_interfaces[:5]
            
        except Exception as e:
            logger.error("Failed to suggest interfaces", error=str(e))
            return []
    
    def _extract_problem_keywords(self, problem_description: str) -> List[str]:
        """从问题描述中提取关键词"""
        keywords = []
        
        problem_lower = problem_description.lower()
        
        # 网络连接相关
        if any(word in problem_lower for word in ["连接", "连通", "ping", "无法访问", "超时"]):
            keywords.extend(["连通性", "ping", "网络"])
        
        # 端口相关
        if any(word in problem_lower for word in ["端口", "接口", "down", "故障"]):
            keywords.extend(["端口", "接口", "状态"])
        
        # 设备相关
        if any(word in problem_lower for word in ["设备", "交换机", "路由器", "服务器"]):
            keywords.extend(["设备", "状态", "监控"])
        
        # IP地址相关
        if any(word in problem_lower for word in ["ip", "地址", "分配", "冲突"]):
            keywords.extend(["ip", "地址", "管理"])
        
        return keywords
    
    def _calculate_relevance_score(
        self, 
        problem_description: str, 
        interface_name: str,
        interface_description: str,
        interface_tags: List[str]
    ) -> float:
        """计算接口与问题的相关性得分"""
        score = 0.0
        
        problem_lower = problem_description.lower()
        name_lower = interface_name.lower()
        desc_lower = interface_description.lower()
        
        # 名称匹配
        if any(word in name_lower for word in problem_lower.split()):
            score += 0.5
        
        # 描述匹配
        common_words = set(problem_lower.split()) & set(desc_lower.split())
        score += len(common_words) * 0.1
        
        # 标签匹配
        for tag in interface_tags:
            if tag.lower() in problem_lower:
                score += 0.3
        
        return min(score, 1.0)  # 限制最大得分为1.0
    
    async def get_interface_usage_examples(self, interface_name: str) -> List[Dict[str, Any]]:
        """获取接口使用示例"""
        try:
            spec = await self.get_interface_spec(interface_name)
            if not spec:
                return []
            
            examples = []
            
            # 从接口规范中获取示例
            for example in spec.examples:
                examples.append({
                    "type": example.get("type", "unknown"),
                    "content": example.get("content", example.get("command", "")),
                    "description": example.get("description", "")
                })
            
            # 生成基础调用示例
            if not examples and spec.path and spec.method:
                basic_example = self._generate_basic_example(spec)
                if basic_example:
                    examples.append(basic_example)
            
            return examples
            
        except Exception as e:
            logger.error("Failed to get interface usage examples", interface_name=interface_name, error=str(e))
            return []
    
    def _generate_basic_example(self, spec: InterfaceSpec) -> Optional[Dict[str, Any]]:
        """生成基础调用示例"""
        try:
            # 构建curl命令
            curl_parts = [f"curl -X {spec.method}"]
            
            # 添加URL
            url = f"http://localhost:8080/api/v1{spec.path}"
            
            # 处理路径参数
            path_params = spec.parameters.get("path", [])
            for param in path_params:
                placeholder = f"{{{param.name}}}"
                example_value = param.example or "example_value"
                url = url.replace(placeholder, example_value)
            
            curl_parts.append(f'"{url}"')
            
            # 添加请求头
            if spec.auth_type:
                curl_parts.append('-H "Authorization: Bearer YOUR_TOKEN"')
            
            curl_parts.append('-H "Content-Type: application/json"')
            
            # 添加查询参数
            query_params = spec.parameters.get("query", [])
            if query_params:
                query_parts = []
                for param in query_params:
                    example_value = param.example or "example_value"
                    query_parts.append(f"{param.name}={example_value}")
                
                if query_parts:
                    curl_parts[1] = curl_parts[1][:-1] + "?" + "&".join(query_parts) + '"'
            
            # 添加请求体
            body_params = spec.parameters.get("body", [])
            if body_params and spec.method.upper() in ["POST", "PUT", "PATCH"]:
                body_data = {}
                for param in body_params:
                    if param.example:
                        body_data[param.name] = param.example
                    elif param.type == "string":
                        body_data[param.name] = "example_string"
                    elif param.type == "integer":
                        body_data[param.name] = 123
                    else:
                        body_data[param.name] = "example_value"
                
                import json
                curl_parts.append(f"-d '{json.dumps(body_data, ensure_ascii=False)}'")
            
            return {
                "type": "curl",
                "content": " \\\n  ".join(curl_parts),
                "description": f"{spec.name} 基础调用示例"
            }
            
        except Exception as e:
            logger.error("Failed to generate basic example", error=str(e))
            return None


# 全局服务实例
_interface_knowledge_service: Optional[InterfaceKnowledgeService] = None


async def get_interface_knowledge_service() -> InterfaceKnowledgeService:
    """获取接口知识库服务实例"""
    global _interface_knowledge_service
    if _interface_knowledge_service is None:
        _interface_knowledge_service = InterfaceKnowledgeService()
        await _interface_knowledge_service.initialize()
    return _interface_knowledge_service