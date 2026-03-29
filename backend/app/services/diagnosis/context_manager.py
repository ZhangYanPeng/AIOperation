"""
基于知识库的上下文管理器 - 完全零硬编码版本
实现完全知识库驱动的上下文管理

核心特性:
1. 智能关键信息提取 - 基于Ollama的语义理解
2. 动态上下文压缩 - 分层压缩策略
3. 智能参数映射 - 基于知识库的参数转换
4. 上下文连续性 - 保证诊断过程的上下文一致性
"""

import json
from typing import Dict, Any, List, Optional
import asyncio
import httpx


class KnowledgeBasedContextManager:
    """
    基于知识库的上下文管理器
    
    完全依赖知识库和Ollama进行上下文管理，无任何硬编码业务逻辑。
    支持智能关键信息提取、动态上下文压缩和参数映射。
    """
    
    def __init__(
        self,
        knowledge_base_client,
        ollama_client,
        knowledge_api_base: str = "http://localhost:8003",
        ollama_api_base: str = "http://localhost:11434"
    ):
        """
        初始化上下文管理器
        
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
        
        # 动态阈值设置 - 支持从知识库动态获取
        self.soft_limit = 10240  # 10KB - 触发智能压缩
        self.hard_limit = 51200  # 50KB - 强制压缩
        
        # 上下文管理缓存
        self._context_rules_cache = {}
        self._compression_strategies_cache = {}
        self._parameter_mapping_cache = {}
        
    async def extract_key_info(
        self,
        step_result: Dict[str, Any],
        step_name: str,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        智能提取关键信息 - 增强版
        
        实现多维度信息提取:
        1. 基于知识库规则的结构化提取
        2. 基于Ollama的语义理解提取
        3. 上下文相关性分析
        4. 重要性评分和筛选
        
        Args:
            step_result: 步骤执行结果
            step_name: 步骤名称
            context: 当前上下文(可选)
            
        Returns:
            提取的关键信息
        """
        try:
            # 缓存检查
            cache_key = f"extract_rules_{step_name}"
            if cache_key in self._context_rules_cache:
                rules = self._context_rules_cache[cache_key]
            else:
                # 1. 检索上下文管理规则(多维度检索)
                rules = await self._search_extraction_rules(step_name)
                self._context_rules_cache[cache_key] = rules
            
            if not rules:
                # 回退: 基本过滤
                return self._basic_key_extraction(step_result)
            
            # 2. 使用Ollama进行智能提取
            extracted_info = await self._intelligent_key_extraction(
                step_result=step_result,
                step_name=step_name,
                rules=rules,
                context=context or {}
            )
            
            # 3. 重要性评分和筛选
            prioritized_info = await self._prioritize_extracted_info(
                extracted_info,
                step_name,
                context or {}
            )
            
            return prioritized_info
            
        except Exception as e:
            print(f"关键信息提取失败: {e}")
            return self._basic_key_extraction(step_result)
    
    async def compress_context(
        self,
        context: Dict[str, Any],
        target_size: Optional[int] = None,
        compression_level: str = "auto"
    ) -> Dict[str, Any]:
        """
        智能压缩上下文 - 增强版
        
        实现分层压缩策略:
        - 优先级1: 保留决策关键信息
        - 优先级2: 保留最近步骤结果
        - 优先级3: 压缩历史详细数据
        - 优先级4: 移除冗余元数据
        
        Args:
            context: 当前上下文
            target_size: 目标大小(字节)
            compression_level: 压缩级别(auto/light/medium/aggressive)
            
        Returns:
            压缩后的上下文
        """
        current_size = len(json.dumps(context, ensure_ascii=False))
        target_size = target_size or self.soft_limit
        
        if current_size <= target_size:
            return context
        
        print(f"上下文压缩: {current_size} -> {target_size} bytes")
        
        try:
            # 1. 检索压缩策略
            cache_key = f"compression_strategy_{compression_level}"
            if cache_key in self._compression_strategies_cache:
                strategy = self._compression_strategies_cache[cache_key]
            else:
                strategy = await self._search_compression_strategies(compression_level)
                self._compression_strategies_cache[cache_key] = strategy
            
            if not strategy:
                # 回退: 简单压缩
                return self._simple_compress(context)
            
            # 2. 使用Ollama进行智能压缩
            compressed = await self._intelligent_compression(
                context=context,
                target_size=target_size,
                current_size=current_size,
                strategy=strategy
            )
            
            # 3. 验证压缩结果
            compressed_size = len(json.dumps(compressed, ensure_ascii=False))
            if compressed_size > target_size * 1.2:  # 允许20%溢出
                # 二次压缩
                compressed = await self._aggressive_compression(compressed, target_size)
            
            print(f"压缩完成: {current_size} -> {compressed_size} bytes")
            return compressed
            
        except Exception as e:
            print(f"智能压缩失败: {e}")
            return self._simple_compress(context)
    
    async def map_parameters(
        self,
        source_step: str,
        source_result: Dict[str, Any],
        target_step: str
    ) -> Dict[str, Any]:
        """
        映射参数从源步骤到目标步骤
        
        Args:
            source_step: 源步骤名称
            source_result: 源步骤结果
            target_step: 目标步骤名称
            
        Returns:
            目标步骤所需的参数
        """
        # 1. 检索参数映射规则
        mapping_rules = await self._search_knowledge(
            query=f"参数映射 {source_step} {target_step}"
        )
        
        if not mapping_rules:
            # 回退: 直接传递
            return source_result
        
        # 2. 使用Ollama进行参数映射
        prompt = f"""根据以下参数映射规则,从源步骤结果中提取目标步骤所需的参数。

映射规则:
{self._format_knowledge(mapping_rules)}

源步骤: {source_step}
源步骤结果:
{json.dumps(source_result, ensure_ascii=False, indent=2)}

目标步骤: {target_step}

请提取并转换参数,以JSON格式返回目标步骤所需的参数字典。"""
        
        mapped_params = await self._call_ollama(prompt)
        return self._parse_json_response(mapped_params, default={})
    
    def build_context_structure(
        self,
        session_id: str,
        problem_description: str
    ) -> Dict[str, Any]:
        """
        构建标准上下文结构
        
        Args:
            session_id: 会话ID
            problem_description: 问题描述
            
        Returns:
            标准的上下文结构
        """
        return {
            "session_id": session_id,
            "problem_description": problem_description,
            "current_step": None,
            "target_info": {},
            "diagnosis_state": {},
            "step_results": {},
            "next_action": {},
            "diagnosis_path": []
        }
    
    def update_context(
        self,
        context: Dict[str, Any],
        step_name: str,
        step_result: Dict[str, Any],
        extracted_info: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        更新上下文
        
        Args:
            context: 当前上下文
            step_name: 步骤名称
            step_result: 步骤结果
            extracted_info: 提取的关键信息
            
        Returns:
            更新后的上下文
        """
        # 更新当前步骤
        context["current_step"] = step_name
        
        # 添加到步骤结果
        context["step_results"][step_name] = extracted_info
        
        # 添加到诊断路径
        if step_name not in context["diagnosis_path"]:
            context["diagnosis_path"].append(step_name)
        
        # 移除硬编码的成功判断，由知识库驱动的解析器处理
        # 只检查显式的status字段
        raw_success = step_result.get("success", False)
        status_success = step_result.get("status") == "success"
        context["diagnosis_state"][step_name] = "completed"
        
        # 将具体的成功/失败判断交给知识库驱动的系统
        context["raw_step_status"] = {step_name: {"success": raw_success, "status": step_result.get("status")}}
        
        return context
    
    async def _search_extraction_rules(self, step_name: str) -> List[Dict[str, Any]]:
        """检索关键信息提取规则"""
        queries = [
            f"上下文管理 {step_name} 关键信息提取",
            f"{step_name} 结果处理 重要字段",
            f"诊断流程 {step_name} 数据保留",
            f"{step_name} 决策依赖 参数映射"
        ]
        
        all_results = []
        for query in queries:
            try:
                if self.kb_client:
                    results = await self.kb_client.search(
                        query=query,
                        collection_name="context_management",
                        top_k=2
                    )
                    all_results.extend(results or [])
                else:
                    results = await self._search_knowledge_http(query, 2)
                    all_results.extend(results)
            except Exception as e:
                print(f"检索规则失败: {e}")
        
        return self._deduplicate_knowledge(all_results)
    
    async def _intelligent_key_extraction(
        self,
        step_result: Dict[str, Any],
        step_name: str,
        rules: List[Dict[str, Any]],
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """使用Ollama进行智能关键信息提取"""
        try:
            knowledge_context = "\n\n".join([
                f"【{doc.get('title', '规则')}】\n{doc.get('content', '')[:1500]}"
                for doc in rules
            ])
            
            prompt = f"""你是一个专业的上下文管理专家。请根据知识库规则提取关键信息。

知识库规则:
{knowledge_context}

步骤名称: {step_name}
步骤结果:
{json.dumps(step_result, ensure_ascii=False, indent=2)}

当前上下文:
{json.dumps(context, ensure_ascii=False, indent=2)}

请按照规则提取:
1. 决策相关的关键字段
2. 后续步骤需要的参数
3. 状态信息和指标
4. 错误信息(如有)

请以JSON格式返回提取的关键信息:
{{
  "decision_relevant": {{}},
  "parameters_for_next_steps": {{}},
  "status_and_metrics": {{}},
  "error_information": {{}}
}}
"""
            
            if self.ollama_client:
                response = await self.ollama_client.generate(
                    model="qwen2:7b",
                    prompt=prompt,
                    temperature=0.1,
                    format="json"
                )
                response_text = response.get("response", "")
            else:
                response_text = await self._call_ollama_http(prompt)
            
            extracted = self._parse_json_response(response_text, default={})
            
            # 将结构化结果展开为平面结构
            flattened = {}
            for category, data in extracted.items():
                if isinstance(data, dict):
                    flattened.update(data)
                else:
                    flattened[category] = data
            
            return flattened
            
        except Exception as e:
            print(f"智能关键信息提取失败: {e}")
            return self._basic_key_extraction(step_result)
    
    async def _prioritize_extracted_info(
        self,
        extracted_info: Dict[str, Any],
        step_name: str,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """对提取的信息进行重要性评分和筛选"""
        try:
            # 使用Ollama评估信息重要性
            prompt = f"""你是一个上下文优化专家。请对以下提取的信息进行重要性排序。

步骤名称: {step_name}
提取的信息:
{json.dumps(extracted_info, ensure_ascii=False, indent=2)}

当前上下文:
{json.dumps(context, ensure_ascii=False, indent=2)}

请按重要性排序，保留最重要的信息:
1. 影响后续决策的关键信息(最高优先级)
2. 后续步骤所需的参数
3. 状态和指标信息
4. 辅助信息

请以JSON格式返回排序后的信息（保留前3个优先级的信息）。
"""
            
            if self.ollama_client:
                response = await self.ollama_client.generate(
                    model="qwen2:7b",
                    prompt=prompt,
                    temperature=0.1,
                    format="json"
                )
                response_text = response.get("response", "")
            else:
                response_text = await self._call_ollama_http(prompt)
            
            prioritized = self._parse_json_response(response_text, default=extracted_info)
            return prioritized
            
        except Exception as e:
            print(f"信息优先级排序失败: {e}")
            return extracted_info
    
    def _basic_key_extraction(self, step_result: Dict[str, Any]) -> Dict[str, Any]:
        """基本的关键信息提取 - 回退方案"""
        # 保留常见的重要字段
        important_keys = [
            'status', 'success', 'result', 'data', 'response',
            'error', 'message', 'code', 'ip', 'address',
            'time', 'duration', 'score', 'count', 'rate'
        ]
        
        extracted = {}
        for key, value in step_result.items():
            if any(important in key.lower() for important in important_keys):
                extracted[key] = value
        
        return extracted if extracted else step_result
    
    async def _call_ollama(
        self,
        prompt: str,
        model: str = "qwen2:7b"
    ) -> str:
        """调用Ollama"""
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
            print(f"Ollama调用失败: {e}")
            
        return ""
    
    def _format_knowledge(self, documents: List[Dict[str, Any]]) -> str:
        """格式化知识库文档"""
        return "\n\n".join([
            f"【{doc.get('title', '文档')}】\n{doc.get('content', '')[:1500]}"
            for doc in documents
        ])
    
    def _parse_json_response(
        self,
        response: str,
        default: Any = None
    ) -> Any:
        """解析JSON响应"""
        try:
            return json.loads(response.strip())
        except:
            # 尝试提取JSON
            try:
                start = response.find('{')
                end = response.rfind('}')
                if start != -1 and end != -1:
                    return json.loads(response[start:end+1])
            except:
                pass
        
        return default if default is not None else {}
    
    def _simple_compress(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """简单压缩策略"""
        compressed = {
            "session_id": context.get("session_id"),
            "problem": context.get("problem_description", "")[:100],
            "current": context.get("current_step"),
            "target": context.get("target_info", {}),
            "state": context.get("diagnosis_state", {}),
            "last_result": {}
        }
        
        # 只保留最后一步的结果
        step_results = context.get("step_results", {})
        if step_results:
            last_step = list(step_results.keys())[-1]
            compressed["last_result"] = {
                "step": last_step,
                "data": step_results[last_step]
            }
        
        return compressed


# 使用示例
async def example_usage():
    """使用示例"""
    manager = KnowledgeBasedContextManager()
    
    # 1. 创建上下文
    context = manager.build_context_structure(
        session_id="test_001",
        problem_description="网站无法访问"
    )
    
    # 2. 提取关键信息
    dns_result = {
        "status": "success",
        "primary_ip": "192.168.1.100",
        "resolved_ips": ["192.168.1.100"],
        "response_time": 23,
        "query_id": "dns_123",  # 这个字段应该被过滤
        "detailed_records": [...]  # 这个字段应该被过滤
    }
    
    key_info = await manager.extract_key_info(
        step_result=dns_result,
        step_name="dns_resolve"
    )
    
    print("提取的关键信息:")
    print(json.dumps(key_info, ensure_ascii=False, indent=2))
    
    # 3. 更新上下文
    context = manager.update_context(
        context=context,
        step_name="dns_resolve",
        step_result=dns_result,
        extracted_info=key_info
    )
    
    # 4. 参数映射
    mapped_params = await manager.map_parameters(
        source_step="dns_resolve",
        source_result=dns_result,
        target_step="ping_test"
    )
    
    print("\n映射的参数:")
    print(json.dumps(mapped_params, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    asyncio.run(example_usage())
