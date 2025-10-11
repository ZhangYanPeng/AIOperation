"""
知识库驱动的智能解析器
基于知识库的API结果解析引擎
"""

import asyncio
import json
from typing import Dict, Any, List, Optional
import httpx


class KnowledgeDrivenParser:
    """基于知识库的智能解析器"""
    
    def __init__(
        self,
        knowledge_api_base: str = "http://localhost:8003",
        ollama_api_base: str = "http://localhost:11434"
    ):
        """
        初始化解析器
        
        Args:
            knowledge_api_base: 知识库API基础URL
            ollama_api_base: Ollama API基础URL
        """
        self.knowledge_api_base = knowledge_api_base
        self.ollama_api_base = ollama_api_base
        
    async def parse_api_result(
        self,
        api_name: str,
        result: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        解析API结果
        
        Args:
            api_name: API名称(如 "dns_resolve", "ping_test", "http_check")
            result: API返回的原始结果
            context: 当前上下文信息
            
        Returns:
            解析后的结构化结果,包含:
            - success: 是否成功
            - extracted_info: 提取的关键信息
            - next_step: 建议的下一步操作
            - user_message: 用户友好的描述
        """
        # 1. 从知识库检索解析规则
        knowledge = await self._search_knowledge(
            query=f"API解析规则 {api_name}"
        )
        
        if not knowledge:
            return self._fallback_parse(api_name, result)
        
        # 2. 构造Ollama提示词
        prompt = self._build_parse_prompt(
            api_name=api_name,
            result=result,
            knowledge=knowledge,
            context=context or {}
        )
        
        # 3. 调用Ollama进行智能解析
        parsed_response = await self._call_ollama(prompt)
        
        # 4. 提取结构化结果
        return self._extract_structured_result(parsed_response)
    
    async def _search_knowledge(
        self,
        query: str,
        max_results: int = 3
    ) -> List[Dict[str, Any]]:
        """
        从知识库检索相关内容
        
        Args:
            query: 检索查询
            max_results: 最大结果数
            
        Returns:
            检索到的知识库文档列表
        """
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
            print(f"知识库检索失败: {e}")
        
        return []
    
    def _build_parse_prompt(
        self,
        api_name: str,
        result: Dict[str, Any],
        knowledge: List[Dict[str, Any]],
        context: Dict[str, Any]
    ) -> str:
        """
        构造Ollama解析提示词
        
        Args:
            api_name: API名称
            result: API结果
            knowledge: 知识库内容
            context: 上下文信息
            
        Returns:
            完整的提示词
        """
        # 组织知识库内容
        knowledge_context = "\n\n".join([
            f"【{doc.get('title', '文档')}】\n{doc.get('content', '')[:2000]}"
            for doc in knowledge
        ])
        
        prompt = f"""你是一个专业的运维诊断系统分析专家。请根据以下知识库内容,分析API调用结果。

知识库内容:
{knowledge_context}

API名称: {api_name}

API返回结果:
{json.dumps(result, ensure_ascii=False, indent=2)}

当前上下文:
{json.dumps(context, ensure_ascii=False, indent=2)}

请按照知识库中的指导,完成以下任务:

1. 判断API调用是否成功
2. 提取关键信息(根据知识库中的"关键信息保留"部分)
3. 根据结果决定下一步操作(根据知识库中的"决策分支"部分)
4. 生成用户友好的结果描述

请以JSON格式返回,格式如下:
{{
  "success": true/false,
  "extracted_info": {{
    "关键字段名": "值",
    ...
  }},
  "next_step": {{
    "action": "下一步操作名称",
    "parameters": {{}},
    "reason": "选择该操作的原因"
  }},
  "user_message": "用户友好的描述"
}}

注意:严格按照JSON格式返回,不要包含其他内容。"""
        
        return prompt
    
    async def _call_ollama(
        self,
        prompt: str,
        model: str = "qwen2:7b"
    ) -> str:
        """
        调用Ollama进行分析
        
        Args:
            prompt: 提示词
            model: 模型名称
            
        Returns:
            Ollama的响应文本
        """
        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                response = await client.post(
                    f"{self.ollama_api_base}/api/generate",
                    json={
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
        当知识库检索失败时的回退解析
        
        Args:
            api_name: API名称
            result: API结果
            
        Returns:
            基本的解析结果
        """
        # 基本的成功/失败判断
        success = result.get("success", False) or result.get("status") == "success"
        
        return {
            "success": success,
            "extracted_info": result,
            "next_step": {
                "action": "unknown",
                "parameters": {},
                "reason": "知识库检索失败,无法确定下一步"
            },
            "user_message": f"API {api_name} 执行{'成功' if success else '失败'}"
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
