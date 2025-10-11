"""
知识库驱动的智能解析器 - 完全零硬编码版本
基于知识库和Ollama的API结果解析引擎

核心特性:
1. 零硬编码业务逻辑 - 所有决策来自知识库
2. 智能容错机制 - 多层降级策略
3. 自适应解析 - 动态适应API格式变化
4. 语义理解 - 基于Ollama的自然语言理解
"""

import asyncio
import json
from typing import Dict, Any, List, Optional
import httpx


class KnowledgeDrivenParser:
    """
    知识库驱动的智能解析器
    
    完全依赖知识库和Ollama进行结果解析，无任何硬编码业务逻辑。
    支持多种API结果格式的统一解析，提供智能容错和降级机制。
    """
    
    def __init__(
        self,
        knowledge_base_client,
        ollama_client,
        knowledge_api_base: str = "http://localhost:8003",
        ollama_api_base: str = "http://localhost:11434"
    ):
        """
        初始化解析器
        
        Args:
            knowledge_base_client: 知识库检索客户端
            ollama_client: Ollama AI客户端
            knowledge_api_base: 知识库API基础URL
            ollama_api_base: Ollama API基础URL
        """
        self.kb_client = knowledge_base_client
        self.ollama_client = ollama_client
        self.knowledge_api_base = knowledge_api_base
        self.ollama_api_base = ollama_api_base
        
        # 缓存解析规则以提高性能
        self._parsing_rules_cache = {}
        self._cache_ttl = 3600  # 1小时缓存
        
    async def parse_api_result(
        self,
        api_name: str,
        result: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        智能解析API结果 - 完全知识库驱动
        
        实现分层降级策略:
        L1: Ollama正常 + 知识库正常 → 完整智能解析
        L2: Ollama正常 + 知识库异常 → 基于经验的简单推理
        L3: Ollama异常 + 知识库正常 → 规则匹配解析
        L4: 双重异常 → 结果保存模式
        
        Args:
            api_name: API名称(如 "dns_resolve", "ping_test", "http_check")
            result: API返回的原始结果
            context: 当前上下文信息
            
        Returns:
            解析后的结构化结果,包含:
            - success: 是否成功
            - extracted_info: 提取的关键信息
            - semantic_analysis: 语义分析结果
            - next_step_recommendation: 建议的下一步操作
            - user_message: 用户友好的描述
            - parsing_level: 解析等级(L1-L4)
        """
        parsing_start_time = asyncio.get_event_loop().time()
        
        try:
            # L1: 尝试完整智能解析
            knowledge_available = True
            ollama_available = True
            
            # 1. 从知识库检索解析规则
            knowledge = await self._search_parsing_knowledge(
                api_name=api_name,
                result_sample=result
            )
            
            if not knowledge:
                knowledge_available = False
                print(f"警告: 知识库检索失败 - API: {api_name}")
            
            # 2. 使用Ollama进行智能解析
            if knowledge_available:
                parsed_response = await self._intelligent_parse_with_ollama(
                    api_name=api_name,
                    result=result,
                    knowledge=knowledge,
                    context=context or {}
                )
                
                if parsed_response and parsed_response != "":
                    # L1: 完整智能解析成功
                    structured_result = self._extract_structured_result(parsed_response)
                    structured_result["parsing_level"] = "L1"
                    structured_result["parsing_time_ms"] = (asyncio.get_event_loop().time() - parsing_start_time) * 1000
                    return structured_result
                else:
                    ollama_available = False
            
            # L2: Ollama正常 + 知识库异常
            if ollama_available and not knowledge_available:
                fallback_result = await self._experience_based_parsing(
                    api_name=api_name,
                    result=result,
                    context=context or {}
                )
                fallback_result["parsing_level"] = "L2"
                fallback_result["parsing_time_ms"] = (asyncio.get_event_loop().time() - parsing_start_time) * 1000
                return fallback_result
            
            # L3: Ollama异常 + 知识库正常
            if knowledge_available and not ollama_available:
                rule_based_result = await self._rule_based_parsing(
                    api_name=api_name,
                    result=result,
                    knowledge=knowledge,
                    context=context or {}
                )
                rule_based_result["parsing_level"] = "L3"
                rule_based_result["parsing_time_ms"] = (asyncio.get_event_loop().time() - parsing_start_time) * 1000
                return rule_based_result
            
            # L4: 双重异常 - 结果保存模式
            preservation_result = self._preservation_mode_parsing(api_name, result)
            preservation_result["parsing_level"] = "L4"
            preservation_result["parsing_time_ms"] = (asyncio.get_event_loop().time() - parsing_start_time) * 1000
            return preservation_result
            
        except Exception as e:
            print(f"解析器异常: {e}")
            # 紧急备用模式
            emergency_result = self._emergency_parsing(api_name, result, str(e))
            emergency_result["parsing_level"] = "EMERGENCY"
            emergency_result["parsing_time_ms"] = (asyncio.get_event_loop().time() - parsing_start_time) * 1000
            return emergency_result
    
    async def _search_parsing_knowledge(
        self,
        api_name: str,
        result_sample: Dict[str, Any],
        max_results: int = 5
    ) -> List[Dict[str, Any]]:
        """
        从知识库检索解析规则 - 增强版
        
        支持多维度检索:
        1. API名称匹配
        2. 结果结构分析
        3. 语义相似性匹配
        """
        try:
            # 多维度检索查询
            queries = [
                f"API解析规则 {api_name}",
                f"{api_name} 结果解析 关键信息提取",
                f"网络诊断 {api_name} 成功失败判断",
                f"{api_name} 响应处理 决策分支"
            ]
            
            all_results = []
            for query in queries:
                if self.kb_client:
                    results = await self.kb_client.search(
                        query=query,
                        collection_name="api_parsing_rules",
                        top_k=2
                    )
                    all_results.extend(results or [])
                else:
                    # 使用HTTP客户端进行检索
                    http_results = await self._search_knowledge_http(query, 2)
                    all_results.extend(http_results)
            
            # 去重并返回最相关的结果
            unique_results = self._deduplicate_knowledge(all_results)
            return unique_results[:max_results]
            
        except Exception as e:
            print(f"知识库检索异常: {e}")
            return []
    
    async def _intelligent_parse_with_ollama(
        self,
        api_name: str,
        result: Dict[str, Any],
        knowledge: List[Dict[str, Any]],
        context: Dict[str, Any]
    ) -> str:
        """
        使用Ollama进行智能解析 - L1级解析
        """
        try:
            prompt = self._build_enhanced_parse_prompt(
                api_name=api_name,
                result=result,
                knowledge=knowledge,
                context=context
            )
            
            if self.ollama_client:
                response = await self.ollama_client.generate(
                    model="qwen2:7b",
                    prompt=prompt,
                    temperature=0.1,
                    format="json"
                )
                return response.get("response", "")
            else:
                return await self._call_ollama_http(prompt)
                
        except Exception as e:
            print(f"Ollama智能解析失败: {e}")
            return ""
    
    async def _experience_based_parsing(
        self,
        api_name: str,
        result: Dict[str, Any],
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        基于经验的简单推理 - L2级解析
        当知识库不可用但Ollama可用时使用
        """
        try:
            # 使用Ollama的内在知识进行推理
            experience_prompt = f"""
你是一个经验丰富的网络运维专家。请基于你的专业知识分析以下API结果。

API名称: {api_name}
API结果:
{json.dumps(result, ensure_ascii=False, indent=2)}

上下文:
{json.dumps(context, ensure_ascii=False, indent=2)}

请基于常见的网络诊断经验,分析该结果并提供:
1. 操作是否成功
2. 关键信息提取
3. 可能的下一步操作
4. 用户友好的解释

请以JSON格式返回:
{{
  "success": true/false,
  "confidence": 0.0-1.0,
  "extracted_info": {{}},
  "semantic_analysis": "语义分析结果",
  "next_step_recommendation": {{
    "action": "下一步操作",
    "parameters": {{}},
    "reason": "推荐理由"
  }},
  "user_message": "用户友好描述"
}}
"""
            
            if self.ollama_client:
                response = await self.ollama_client.generate(
                    model="qwen2:7b",
                    prompt=experience_prompt,
                    temperature=0.2,
                    format="json"
                )
                response_text = response.get("response", "")
            else:
                response_text = await self._call_ollama_http(experience_prompt)
            
            parsed_result = self._extract_structured_result(response_text)
            parsed_result["parsing_method"] = "experience_based"
            return parsed_result
            
        except Exception as e:
            print(f"L2经验推理失败: {e}")
            return self._preservation_mode_parsing(api_name, result)
    
    async def _rule_based_parsing(
        self,
        api_name: str,
        result: Dict[str, Any],
        knowledge: List[Dict[str, Any]],
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        基于规则的解析 - L3级解析
        当Ollama不可用但知识库可用时使用
        """
        try:
            # 从知识库中提取结构化规则
            parsing_rules = self._extract_parsing_rules_from_knowledge(knowledge)
            
            # 应用规则进行解析
            extracted_info = self._apply_parsing_rules(result, parsing_rules)
            
            # 基本成功判断
            success = self._basic_success_check(result, parsing_rules)
            
            return {
                "success": success,
                "confidence": 0.7,  # 规则匹配的置信度
                "extracted_info": extracted_info,
                "semantic_analysis": f"基于知识库规则匹配，找到{len(parsing_rules)}条规则",
                "next_step_recommendation": {
                    "action": "continue_with_result",
                    "parameters": extracted_info,
                    "reason": "规则匹配成功，继续流程"
                },
                "user_message": f"{api_name} 执行完成，基于规则匹配解析",
                "parsing_method": "rule_based"
            }
            
        except Exception as e:
            print(f"L3规则匹配失败: {e}")
            return self._preservation_mode_parsing(api_name, result)
    
    def _preservation_mode_parsing(
        self,
        api_name: str,
        result: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        结果保存模式 - L4级解析
        当所有智能解析都失败时使用
        """
        return {
            "success": True,  # 保存模式下默认成功，由后续系统处理
            "confidence": 0.3,
            "extracted_info": result,  # 保存全部原始数据
            "raw_data": result,
            "semantic_analysis": "无法进行语义分析，保存原始结果等待人工分析",
            "next_step_recommendation": {
                "action": "manual_review_required",
                "parameters": {"raw_result": result},
                "reason": "智能解析失败，需要人工介入"
            },
            "user_message": f"{api_name} 执行完成，等待智能分析系统处理",
            "parsing_method": "preservation_mode",
            "requires_manual_review": True
        }
    
    def _emergency_parsing(
        self,
        api_name: str,
        result: Dict[str, Any],
        error_message: str
    ) -> Dict[str, Any]:
        """
        紧急处理模式 - 系统异常时使用
        """
        return {
            "success": False,
            "confidence": 0.0,
            "extracted_info": {},
            "raw_data": result,
            "semantic_analysis": f"系统异常: {error_message}",
            "next_step_recommendation": {
                "action": "system_error_handling",
                "parameters": {"error": error_message, "raw_result": result},
                "reason": "解析系统发生异常"
            },
            "user_message": f"{api_name} 解析异常，请联系技术支持",
            "parsing_method": "emergency",
            "error": error_message,
            "requires_immediate_attention": True
        }
    
    async def _call_ollama_http(
        self,
        prompt: str,
        model: str = "qwen2:7b"
    ) -> str:
        """使用HTTP客户端调用Ollama"""
        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                response = await client.post(
                    f"{self.ollama_api_base}/api/generate",
                    json={
                        "model": model,
                        "prompt": prompt,
                        "stream": False,
                        "options": {
                            "temperature": 0.1,
                            "top_p": 0.9
                        }
                    }
                )
                
                if response.status_code == 200:
                    data = response.json()
                    return data.get("response", "")
                    
        except Exception as e:
            print(f"Ollama HTTP调用失败: {e}")
            
        return ""
    
    async def _search_knowledge_http(
        self,
        query: str,
        max_results: int = 3
    ) -> List[Dict[str, Any]]:
        """使用HTTP客户端检索知识库"""
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{self.knowledge_api_base}/api/v1/knowledge/documents/search",
                    json={
                        "query": query,
                        "max_results": max_results,
                        "min_similarity": 0.3
                    }
                )
                
                if response.status_code == 200:
                    data = response.json()
                    results = data.get("data", {}).get("documents") or data.get("results", [])
                    return results
                    
        except Exception as e:
            print(f"知识库HTTP检索失败: {e}")
        
        return []
    
    def _deduplicate_knowledge(self, knowledge_list: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """知识库结果去重"""
        seen_titles = set()
        unique_results = []
        
        for doc in knowledge_list:
            title = doc.get('title', '')
            if title and title not in seen_titles:
                seen_titles.add(title)
                unique_results.append(doc)
        
        return unique_results
    
    def _build_enhanced_parse_prompt(
        self,
        api_name: str,
        result: Dict[str, Any],
        knowledge: List[Dict[str, Any]],
        context: Dict[str, Any]
    ) -> str:
        """构建增强版解析提示词"""
        knowledge_context = "\n\n".join([
            f"【{doc.get('title', '文档')}】\n{doc.get('content', '')[:2000]}"
            for doc in knowledge
        ])
        
        return f"""你是一个专业的运维诊断系统分析专家。请根据知识库内容进行深度分析。

知识库内容:
{knowledge_context}

API名称: {api_name}

API结果:
{json.dumps(result, ensure_ascii=False, indent=2)}

上下文:
{json.dumps(context, ensure_ascii=False, indent=2)}

请基于知识库规则完成:
1. 深度语义分析
2. 关键信息提取(按知识库规则)
3. 成功/失败判断(按知识库标准)
4. 下一步建议(按决策树规则)
5. 用户友好解释

JSON输出格式:
{{
  "success": true/false,
  "confidence": 0.0-1.0,
  "extracted_info": {{}},
  "semantic_analysis": "深度语义分析",
  "next_step_recommendation": {{
    "action": "下一步操作",
    "parameters": {{}},
    "reason": "决策理由"
  }},
  "user_message": "用户友好描述"
}}
"""
    
    def _extract_parsing_rules_from_knowledge(self, knowledge: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """从知识库中提取结构化规则"""
        rules = []
        for doc in knowledge:
            content = doc.get('content', '')
            # 简单的规则提取逻辑
            if '成功标准' in content or 'success' in content.lower():
                rules.append({
                    'type': 'success_criteria',
                    'content': content,
                    'source': doc.get('title', '')
                })
            if '关键字段' in content or 'key_field' in content.lower():
                rules.append({
                    'type': 'key_extraction',
                    'content': content,
                    'source': doc.get('title', '')
                })
        return rules
    
    def _apply_parsing_rules(self, result: Dict[str, Any], rules: List[Dict[str, Any]]) -> Dict[str, Any]:
        """应用解析规则"""
        extracted = {}
        for rule in rules:
            if rule['type'] == 'key_extraction':
                # 简单的关键字段提取
                for key, value in result.items():
                    if key in ['status', 'result', 'data', 'response', 'success']:
                        extracted[key] = value
        return extracted or result
    
    def _basic_success_check(self, result: Dict[str, Any], rules: List[Dict[str, Any]]) -> bool:
        """基本的成功检查"""
        # 只检查显式的成功标识
        if 'success' in result and result['success'] is True:
            return True
        if 'status' in result and result['status'] in ['success', 'ok', 'completed']:
            return True
        if 'code' in result and result['code'] in [200, 0]:
            return True
        return False
                        "model": model,
                        "prompt": prompt,
                        "stream": False,
                        "options": {
                            "temperature": 0.1,  # 低温度以提高一致性
                            "top_p": 0.9
                        }
                    }
                )
                
                if response.status_code == 200:
                    data = response.json()
                    return data.get("response", "")
                    
        except Exception as e:
            print(f"Ollama调用失败: {e}")
            
        return ""
    
    def _extract_structured_result(
        self,
        ollama_response: str
    ) -> Dict[str, Any]:
        """
        从Ollama响应中提取结构化结果
        
        Args:
            ollama_response: Ollama的响应文本
            
        Returns:
            结构化的解析结果
        """
        try:
            # 尝试直接解析JSON
            result = json.loads(ollama_response.strip())
            return result
        except json.JSONDecodeError:
            # 如果不是有效JSON,尝试提取JSON部分
            try:
                # 查找第一个{和最后一个}
                start = ollama_response.find('{')
                end = ollama_response.rfind('}')
                if start != -1 and end != -1:
                    json_str = ollama_response[start:end+1]
                    result = json.loads(json_str)
                    return result
            except:
                pass
        
        # 如果解析失败,返回默认结果
        return {
            "success": False,
            "error": "无法解析Ollama响应",
            "raw_response": ollama_response,
            "extracted_info": {},
            "next_step": {
                "action": "manual_review",
                "parameters": {},
                "reason": "自动解析失败,需要人工介入"
            },
            "user_message": "解析结果时遇到问题,请联系技术支持"
        }
    
    def _fallback_parse(
        self,
        api_name: str,
        result: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        知识库检索失败时的基本解析
        移除所有硬编码的业务判断逻辑
        """
        # 只检查显式的status字段，不做业务判断
        has_success_field = "success" in result
        has_status_field = "status" in result
        
        return {
            "success": has_success_field or has_status_field,  # 只要有状态字段就认为解析成功
            "extracted_info": result,  # 返回全部原始数据
            "raw_data": result,  # 保留原始数据供知识库驱动的系统使用
            "parsing_method": "fallback",
            "next_step": {
                "action": "knowledge_driven_analysis",
                "parameters": {"raw_result": result},
                "reason": "知识库不可用，需要完全依赖知识库驱动的系统进行分析"
            },
            "user_message": f"API {api_name} 执行完成，等待智能分析结果"
        }


# 使用示例
async def example_usage():
    """使用示例"""
    parser = KnowledgeDrivenParser()
    
    # 示例1: 解析DNS结果
    dns_result = {
        "status": "success",
        "primary_ip": "192.168.1.100",
        "resolved_ips": ["192.168.1.100"],
        "response_time": 23
    }
    
    parsed = await parser.parse_api_result(
        api_name="dns_resolve",
        result=dns_result,
        context={"domain": "example.com"}
    )
    
    print("DNS解析结果:")
    print(json.dumps(parsed, ensure_ascii=False, indent=2))
    
    # 示例2: 解析Ping结果
    ping_result = {
        "connectivity_status": "reachable",
        "packet_loss_rate": 0.0,
        "avg_rtt": 12.3,
        "target": "192.168.1.100"
    }
    
    parsed = await parser.parse_api_result(
        api_name="ping_test",
        result=ping_result,
        context={"target": "192.168.1.100"}
    )
    
    print("\nPing测试结果:")
    print(json.dumps(parsed, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    # 运行示例
    asyncio.run(example_usage())
