"""
基于知识库的上下文管理器
实现完全知识库驱动的上下文管理
"""

import json
from typing import Dict, Any, List, Optional
import asyncio
import httpx


class KnowledgeBasedContextManager:
    """基于知识库的上下文管理器"""
    
    def __init__(
        self,
        knowledge_api_base: str = "http://localhost:8003",
        ollama_api_base: str = "http://localhost:11434"
    ):
        """
        初始化上下文管理器
        
        Args:
            knowledge_api_base: 知识库API基础URL
            ollama_api_base: Ollama API基础URL
        """
        self.knowledge_api_base = knowledge_api_base
        self.ollama_api_base = ollama_api_base
        self.soft_limit = 10240  # 10KB
        self.hard_limit = 51200  # 50KB
        
    async def extract_key_info(
        self,
        step_result: Dict[str, Any],
        step_name: str
    ) -> Dict[str, Any]:
        """
        根据知识库指导提取关键信息
        
        Args:
            step_result: 步骤执行结果
            step_name: 步骤名称
            
        Returns:
            提取的关键信息
        """
        # 1. 检索上下文管理规则
        rules = await self._search_knowledge(
            query=f"上下文管理 {step_name} 关键信息提取"
        )
        
        if not rules:
            # 回退: 返回所有结果
            return step_result
        
        # 2. 使用Ollama提取关键信息
        prompt = f"""根据以下知识库中的上下文管理规则,从步骤结果中提取关键信息。

知识库内容:
{self._format_knowledge(rules)}

步骤名称: {step_name}
步骤结果:
{json.dumps(step_result, ensure_ascii=False, indent=2)}

请提取必须保留的关键信息,以JSON格式返回,只保留决策和后续步骤需要的字段。"""
        
        key_info = await self._call_ollama(prompt)
        return self._parse_json_response(key_info, default=step_result)
    
    async def compress_context(
        self,
        context: Dict[str, Any],
        target_size: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        智能压缩上下文
        
        Args:
            context: 当前上下文
            target_size: 目标大小(字节)
            
        Returns:
            压缩后的上下文
        """
        current_size = len(json.dumps(context))
        target_size = target_size or self.soft_limit
        
        if current_size <= target_size:
            return context
        
        # 1. 检索压缩策略
        strategy = await self._search_knowledge(
            query="上下文压缩策略"
        )
        
        if not strategy:
            # 回退: 简单压缩
            return self._simple_compress(context)
        
        # 2. 使用Ollama进行智能压缩
        prompt = f"""根据以下压缩策略,压缩上下文信息。

压缩策略:
{self._format_knowledge(strategy)}

当前上下文大小: {current_size} 字节
目标大小: {target_size} 字节

上下文内容:
{json.dumps(context, ensure_ascii=False, indent=2)}

请按照策略要求压缩上下文,保留最重要的信息,删除冗余数据。以JSON格式返回压缩后的上下文。"""
        
        compressed = await self._call_ollama(prompt)
        return self._parse_json_response(compressed, default=context)
    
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
        
        # 更新诊断状态
        success = step_result.get("success", False) or step_result.get("status") == "success"
        context["diagnosis_state"][step_name] = "✓" if success else "✗"
        
        return context
    
    async def _search_knowledge(
        self,
        query: str,
        max_results: int = 3
    ) -> List[Dict[str, Any]]:
        """从知识库检索内容"""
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
                    return data.get("data", {}).get("documents") or data.get("results", [])
                    
        except Exception as e:
            print(f"知识库检索失败: {e}")
        
        return []
    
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
