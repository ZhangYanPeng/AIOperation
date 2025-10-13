"""
大模型服务抽象层
提供统一的LLM接口
"""
import asyncio
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, AsyncGenerator, Any
from enum import Enum
from app.services.llm.ollama_client import get_ollama_client
from app.core.logging import get_logger

logger = get_logger(__name__)


class ModelType(str, Enum):
    """模型类型枚举"""
    QWEN2 = "qwen2:7b"
    LLAMA3 = "llama3:8b"
    CHATGLM3 = "chatglm3:6b"
    CODELLAMA = "codellama:7b"


class LLMProvider(ABC):
    """LLM提供者抽象基类"""
    
    @abstractmethod
    async def generate(
        self,
        prompt: str,
        model: Optional[str] = None,
        **kwargs
    ) -> str:
        """生成文本"""
        pass
    
    @abstractmethod
    async def chat(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        **kwargs
    ) -> str:
        """对话生成"""
        pass
    
    @abstractmethod
    def stream_generate(
        self,
        prompt: str,
        model: Optional[str] = None,
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """流式生成"""
        pass
    
    @abstractmethod
    def stream_chat(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """流式对话"""
        pass


class OllamaProvider(LLMProvider):
    """Ollama提供者实现"""
    
    def __init__(self, use_requests: bool = True):
        self.client = None
        self.use_requests = use_requests
    
    async def _get_client(self):
        """获取客户端"""
        if self.client is None:
            self.client = await get_ollama_client(use_requests=self.use_requests)
        return self.client
    
    async def generate(
        self,
        prompt: str,
        model: Optional[str] = None,
        system: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> str:
        """生成文本"""
        client = await self._get_client()
        
        try:
            result = await client.generate(
                prompt=prompt,
                model=model,
                system=system,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=False,
                **kwargs
            )
            return result.get("response", "")
        except Exception as e:
            logger.error("Ollama generate failed", error=str(e))
            raise
    
    async def chat(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> str:
        """对话生成"""
        client = await self._get_client()
        
        try:
            result = await client.chat(
                messages=messages,
                model=model,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=False,
                **kwargs
            )
            message = result.get("message", {})
            return message.get("content", "")
        except Exception as e:
            logger.error("Ollama chat failed", error=str(e))
            raise
    
    async def stream_generate(
        self,
        prompt: str,
        model: Optional[str] = None,
        system: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """流式生成，优先使用requests客户端"""
        client = await self._get_client()
        
        try:
            logger.info(f"Starting stream generation, using_requests: {self.use_requests}")
            
            # 直接开始流式生成，不等待完整结果
            model = model or client.default_model
            
            if self.use_requests and hasattr(client, 'use_requests') and client.use_requests and client.requests_client:
                # 使用requests流式客户端
                logger.info("Using requests-based streaming client")
                async for chunk in client.requests_client.stream_generate(
                    prompt=prompt,
                    model=model,
                    system=system,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    **kwargs
                ):
                    yield chunk
            else:
                # 回退到httpx流式响应
                logger.info("Falling back to httpx-based streaming client")
                payload = {
                    "model": model,
                    "prompt": prompt,
                    "stream": True,
                    "options": {
                        "temperature": temperature,
                        **({"num_predict": max_tokens} if max_tokens else {}),
                        **kwargs
                    }
                }
                
                if system:
                    payload["system"] = system
                
                # 直接发起HTTP请求并开始流式处理
                import httpx
                if not hasattr(client, 'client') or not client.client:
                    raise Exception("httpx client not available")
                response = await client.client.post("/api/generate", json=payload)
                response.raise_for_status()
                
                # 立即开始处理流式响应，不等待缓冲
                async for chunk in client._stream_response(response):
                    yield chunk
                
        except Exception as e:
            logger.error("Ollama stream generate failed", error=str(e))
            raise
    
    async def stream_chat(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """流式对话"""
        client = await self._get_client()
        
        try:
            result = await client.chat(
                messages=messages,
                model=model,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=True,
                **kwargs
            )
            async for message in result["response"]:
                content = message.get("content", "")
                if content:
                    yield content
        except Exception as e:
            logger.error("Ollama stream chat failed", error=str(e))
            raise


class LLMService:
    """统一的LLM服务，支持requests流式客户端"""
    
    def __init__(self, provider: Optional[LLMProvider] = None, use_requests: bool = True):
        try:
            self.provider = provider or OllamaProvider(use_requests=use_requests)
            self.use_requests = use_requests
            logger.info(f"LLM service initialized successfully, using_requests: {use_requests}")
        except Exception as e:
            logger.error("Failed to initialize LLM service", error=str(e))
            self.provider = None
    
    async def diagnose_problem(
        self,
        problem_description: str,
        context: Optional[Dict[str, Any]] = None,
        model: Optional[str] = None
    ) -> str:
        """诊断问题"""
        if not self.provider:
            raise RuntimeError("LLM提供者未初始化")
            
        system_prompt = """你是一个专业的运维工程师，擅长诊断和解决各种系统问题。
请根据用户描述的问题，提供详细的分析和解决方案。
你的回答应该包括：
1. 问题分析
2. 可能的原因
3. 排查步骤
4. 解决方案
5. 预防措施

请用中文回答，语言要专业且易懂。"""
        
        if context:
            context_str = "\n".join([f"{k}: {v}" for k, v in context.items()])
            prompt = f"系统上下文信息：\n{context_str}\n\n问题描述：{problem_description}"
        else:
            prompt = f"问题描述：{problem_description}"
        
        return await self.provider.generate(
            prompt=prompt,
            system=system_prompt,
            model=model or ModelType.QWEN2,
            temperature=0.7,
            max_tokens=2000
        )
    
    async def stream_diagnose_problem(
        self,
        problem_description: str,
        context: Optional[Dict[str, Any]] = None,
        model: Optional[str] = None
    ) -> AsyncGenerator[str, None]:
        """流式诊断问题"""
        if not self.provider:
            raise RuntimeError("LLM提供者未初始化")
            
        system_prompt = """你是一个专业的运维工程师，擅长诊断和解决各种系统问题。
请根据用户描述的问题，提供详细的分析和解决方案。
你的回答应该包括：
1. 问题分析
2. 可能的原因
3. 排查步骤
4. 解决方案
5. 预防措施

请用中文回答，语言要专业且易懂。"""
            
        if context:
            context_str = "\n".join([f"{k}: {v}" for k, v in context.items()])
            prompt = f"系统上下文信息：\n{context_str}\n\n问题描述：{problem_description}"
        else:
            prompt = f"问题描述：{problem_description}"
        
        logger.info("Starting stream diagnosis", model=model or ModelType.QWEN2)
        
        try:
            token_count = 0
            async for chunk in self.provider.stream_generate(
                prompt=prompt,
                system=system_prompt,
                model=model or ModelType.QWEN2,
                temperature=0.7,
                max_tokens=2000
            ):
                token_count += 1
                if chunk.strip():  # 只处理非空内容
                    logger.debug(f"LLM yielding token {token_count}: '{chunk[:10]}...'")
                    yield chunk
                    await asyncio.sleep(0)
                
            logger.info("Stream diagnosis completed", total_tokens=token_count)
                
        except Exception as e:
            logger.error("Stream diagnosis failed", error=str(e), exception_type=type(e).__name__)
            raise
    
    async def analyze_execution_result(
        self,
        command: str,
        output: str,
        error: Optional[str] = None,
        model: Optional[str] = None
    ) -> str:
        """分析执行结果"""
        if not self.provider:
            raise RuntimeError("LLM提供者未初始化")
            
        system_prompt = """你是一个专业的运维工程师，擅长分析命令执行结果。
请根据提供的命令、输出和错误信息，提供详细的分析。
你的回答应该包括：
1. 结果解读
2. 关键信息提取
3. 潜在问题识别
4. 后续建议

请用中文回答，语言要专业且易懂。"""
        
        prompt = f"执行命令：{command}\n\n执行输出：\n{output}"
        if error:
            prompt += f"\n\n错误信息：\n{error}"
        
        return await self.provider.generate(
            prompt=prompt,
            system=system_prompt,
            model=model or ModelType.QWEN2,
            temperature=0.3,
            max_tokens=1500
        )
    
    async def generate_execution_steps(
        self,
        problem_analysis: str,
        model: Optional[str] = None
    ) -> List[Dict[str, str]]:
        """生成执行步骤"""
        if not self.provider:
            raise RuntimeError("LLM提供者未初始化")
            
        system_prompt = """你是一个专业的运维工程师，需要根据问题分析生成具体的执行步骤。
请以JSON格式输出步骤列表，每个步骤包含：
- description: 步骤描述
- command: 要执行的命令（如果有）
- type: 步骤类型（check/command/analysis）

示例格式：
[
    {
        "description": "检查系统负载",
        "command": "top -n 1",
        "type": "check"
    }
]"""
        
        prompt = f"问题分析：\n{problem_analysis}\n\n请生成相应的执行步骤："
        
        result = await self.provider.generate(
            prompt=prompt,
            system=system_prompt,
            model=model or ModelType.QWEN2,
            temperature=0.3,
            max_tokens=1000
        )
        
        try:
            import json
            steps = json.loads(result)
            return steps if isinstance(steps, list) else []
        except:
            # 解析失败，返回空列表
            logger.warning("Failed to parse execution steps", result=result)
            return []
    
    async def chat_with_context(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None
    ) -> str:
        """带上下文的对话"""
        if not self.provider:
            raise RuntimeError("LLM提供者未初始化")
            
        return await self.provider.chat(
            messages=messages,
            model=model or ModelType.QWEN2,
            temperature=0.7,
            max_tokens=2000
        )
    
    async def stream_chat_with_context(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None
    ) -> AsyncGenerator[str, None]:
        """流式带上下文的对话"""
        if not self.provider:
            raise RuntimeError("LLM提供者未初始化")
            
        async for chunk in self.provider.stream_chat(
            messages=messages,
            model=model or ModelType.QWEN2,
            temperature=0.7,
            max_tokens=2000
        ):
            yield chunk
    
    async def generate_next_step(
        self,
        problem_description: str,
        context: Optional[Dict[str, Any]] = None,
        model: Optional[str] = None
    ) -> Dict[str, Any]:
        """生成下一步建议 — 逐步引导式诊断的核心方法"""
        if not self.provider:
            raise RuntimeError("LLM提供者未初始化")
        
        # 检查是否是首次诊断
        is_initial = context is None or context.get('previous_steps') is None
        knowledge_results = context.get('knowledge_base_results', []) if context else []
        
        if is_initial:
            # 构建知识库增强的system prompt
            knowledge_text = ""
            if knowledge_results:
                knowledge_text = "\n\n相关知识库信息：\n"
                for idx, result in enumerate(knowledge_results[:3]):
                    title = result.get('metadata', {}).get('title', f'知识条目{idx+1}')
                    content = result.get('content', '')[:500]  # 限制长度
                    knowledge_text += f"\n{idx+1}. {title}\n{content}\n"
            
            system_prompt = f"""你是一个专业的运维工程师。请采用逐步引导的方式诊断问题。

重要：如果知识库中有相关的诊断流程，请优先按照知识库中的步骤执行。{knowledge_text}

请回复 JSON 格式：
{{
  "analysis": "简要问题分析",
  "next_step": {{
    "description": "下一步具体操作描述",
    "command": "具体命令（如需要）",
    "execution_type": "auto",  // auto 或 manual
    "tips": "执行说明和注意事项"
  }},
  "confidence": 0.8,
  "status": "continue"  // continue 或 resolved
}}"""
            
            prompt = f"问题描述：{problem_description}\n\n请给出下一步排查建议："
        else:
            # 构建知识库增强的system prompt  
            knowledge_text = ""
            if knowledge_results:
                knowledge_text = "\n\n相关知识库信息：\n"
                for idx, result in enumerate(knowledge_results[:3]):
                    title = result.get('metadata', {}).get('title', f'知识条目{idx+1}')
                    content = result.get('content', '')[:500]  # 限制长度
                    knowledge_text += f"\n{idx+1}. {title}\n{content}\n"
            
            system_prompt = f"""你是一个专业的运维工程师，正在进行逐步诊断。

重要：如果知识库中有相关的诊断流程，请优先按照知识库中的步骤执行。{knowledge_text}

根据执行结果，请给出下一步建议。回复 JSON 格式：
{{
  "analysis": "对执行结果的分析",
  "next_step": {{
    "description": "下一步具体操作描述",
    "command": "具体命令（如需要）",
    "execution_type": "auto",  // auto 或 manual
    "tips": "执行说明"
  }},
  "confidence": 0.8,
  "status": "continue"  // continue 或 resolved
}}

如果问题已解决，请设置 status 为 "resolved"。"""
            
            # 获取执行结果和历史步骤
            previous_steps = context.get('previous_steps', []) if context else []
            last_result = context.get('last_execution_result', {}) if context else {}
            execution_content = last_result.get('content', '') if last_result else ''
            
            # 构建步骤历史
            steps_history = "\n".join([
                f"步骤{step.get('step_number', i+1)}: {step.get('description', step.get('action', '未知操作'))}"
                for i, step in enumerate(previous_steps)
            ]) if previous_steps else "这是第一次交互"
            
            prompt = f"""原始问题：{problem_description}

已执行的步骤历史：
{steps_history}

用户刚刚提供的执行结果：
"{execution_content}"

请基于用户提供的执行结果，分析当前状况并给出下一步建议："""
        
        try:
            result = await self.provider.generate(
                prompt=prompt,
                system=system_prompt,
                model=model or ModelType.QWEN2,
                temperature=0.3,
                max_tokens=1000
            )
            
            # 尝试解析 JSON 响应
            import json
            try:
                parsed_result = json.loads(result)
                return parsed_result
            except json.JSONDecodeError:
                # 解析失败，返回默认结构
                logger.warning("Failed to parse JSON response", result=result)
                return {
                    "analysis": result,
                    "next_step": {
                        "description": "请手动分析上述建议",
                        "command": "",
                        "execution_type": "manual",
                        "tips": "系统解析失败，请人工介入"
                    },
                    "confidence": 0.5,
                    "status": "continue"
                }
                
        except Exception as e:
            logger.error("Generate next step failed", error=str(e))
            return {
                "analysis": f"生成下一步建议失败: {str(e)}",
                "next_step": {
                    "description": "系统错误，请重试",
                    "command": "",
                    "execution_type": "manual",
                    "tips": "请检查系统状态并重试"
                },
                "confidence": 0.0,
                "status": "error"
            }


# 全局LLM服务实例
_llm_service: Optional[LLMService] = None


def get_llm_service(use_requests: bool = True) -> LLMService:
    """获取LLM服务实例"""
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService(use_requests=use_requests)
    return _llm_service