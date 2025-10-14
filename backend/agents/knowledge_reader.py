"""
知识库文档读取器
负责从知识库文件系统读取文档内容并使用LLM提取结构化信息
"""
import os
import json
from pathlib import Path
from typing import Dict, List, Any, Optional
from app.core.logging import get_logger

logger = get_logger(__name__)


class KnowledgeDocumentReader:
    """知识库文档读取器 - 从向量数据库获取文档内容"""
    
    def __init__(self):
        self.vector_service = None
        logger.info("Knowledge document reader initialized")
    
    async def read_document(self, document_name: str) -> Optional[str]:
        """
        从向量数据库读取知识库文档内容
        
        Args:
            document_name: 文档名称，如 "web_site_diagnosis_example.md"
        
        Returns:
            文档内容字符串，如果读取失败则返回None
        """
        try:
            # 初始化向量服务
            if not self.vector_service:
                from app.services.vector.vector_service import get_vector_service
                try:
                    self.vector_service = await get_vector_service()
                    logger.info("Vector service initialized for knowledge reader")
                except Exception as e:
                    logger.error(f"Failed to initialize vector service: {e}")
                    return None
            
            # 方法1: 通过文件名搜索文档
            search_results = await self.vector_service.search(
                query=document_name,
                top_k=10,  # 增加搜索结果数量
                threshold=0.1  # 进一步降低阈值，确保能找到文档
            )
            
            # 查找完全匹配的文档
            matched_doc = None
            for result in search_results:
                # SearchResult是dataclass，直接访问属性
                metadata = result.metadata
                filename = metadata.get("filename", metadata.get("file_name", ""))
                title = metadata.get("title", "")
                
                # 精确匹配文件名或标题
                if document_name in filename or document_name in title or \
                   filename == document_name or title == document_name:
                    matched_doc = result
                    break
            
            if not matched_doc:
                logger.warning(
                    "Document not found in knowledge base",
                    document=document_name,
                    search_results_count=len(search_results)
                )
                return None
            
            # 获取文档ID
            doc_id = matched_doc.id
            if not doc_id:
                logger.error(f"Document ID not found for: {document_name}")
                return None
            
            # 方法2: 通过文档ID获取完整内容
            if hasattr(self.vector_service, 'es_client') and self.vector_service.es_client:
                # 从 Elasticsearch 获取完整文档内容
                doc_data = await self.vector_service.es_client.get_document(doc_id)
                
                if doc_data and 'content' in doc_data:
                    full_content = doc_data['content']
                    logger.info(
                        "Document read successfully from vector database",
                        document=document_name,
                        doc_id=doc_id,
                        content_length=len(full_content)
                    )
                    return full_content
            
            # 方法3: 如果无法获取完整内容，使用搜索结果中的内容
            content = matched_doc.content
            if content:
                logger.info(
                    "Document content retrieved from search results",
                    document=document_name,
                    content_length=len(content)
                )
                return content
            
            logger.warning(f"No content found for document: {document_name}")
            return None
            
        except Exception as e:
            logger.error(
                "Failed to read document from vector database",
                document=document_name,
                error=str(e)
            )
            return None
    

    
    async def extract_first_step_with_llm(
        self,
        knowledge_content: str,
        knowledge_doc: str,
        classification: Dict[str, Any],
        llm_provider: Any
    ) -> Optional[Dict[str, Any]]:
        """
        使用LLM从知识文档中提取第一步诊断建议
        
        Args:
            knowledge_content: 知识文档的完整内容
            knowledge_doc: 知识文档名称
            classification: 问题分类结果
            llm_provider: LLM提供者实例
        
        Returns:
            结构化的第一步诊断建议
        """
        try:
            diagnosis_type = classification.get("diagnosis_type", "")
            parameters = classification.get("parameters", {})
            
            # 构建提示词
            system_prompt = """你是一个专业的运维诊断专家。你的任务是根据给定的知识库文档内容，提取出第一步诊断步骤的详细信息。

请严格按照以下JSON格式输出：
{
    "analysis": "对诊断流程的整体分析说明，包括当前要诊断的对象和第一步的目的",
    "step": {
        "description": "第一步的简短描述",
        "command": "API调用的JSON字符串，格式如：{\\"method\\": \\"POST\\", \\"endpoint\\": \\"/dns/resolve\\", \\"payload\\": {...}}",
        "execution_type": "auto或manual",
        "tips": "执行提示和说明",
        "step_info": {
            "step_number": 1,
            "name": "步骤名称",
            "source_doc": "知识文档名称",
            "expected_result": "预期结果描述"
        }
    },
    "confidence": 0.95
}

注意：
1. command字段中的JSON需要转义引号
2. 参数占位符用实际值替换
3. analysis要简洁明了，包含📚 emoji
4. tips要详细说明这一步的作用和重要性
"""
            
            user_prompt = f"""# 知识库文档
文档名称：{knowledge_doc}

文档内容：
{knowledge_content[:3000]}  # 只取前3000字符避免过长

# 问题分类信息
诊断类型：{diagnosis_type}
提取的参数：{json.dumps(parameters, ensure_ascii=False)}

请从上述知识库文档中提取第一步诊断步骤的详细信息，并以JSON格式输出。"""
            
            # 调用LLM
            response = await llm_provider.generate(
                prompt=user_prompt,
                system=system_prompt,
                temperature=0.1,
                max_tokens=1000
            )
            
            # 解析JSON响应
            try:
                # 尝试从响应中提取JSON
                import re
                json_match = re.search(r'\{.*\}', response, re.DOTALL)
                if json_match:
                    result = json.loads(json_match.group())
                else:
                    result = json.loads(response)
                
                logger.info(
                    "First step extracted successfully",
                    knowledge_doc=knowledge_doc,
                    step_name=result.get("step", {}).get("description", "")
                )
                
                return result
                
            except json.JSONDecodeError as e:
                logger.error(
                    "Failed to parse LLM response as JSON",
                    response_preview=response[:200],
                    error=str(e)
                )
                return None
            
        except Exception as e:
            logger.error(
                "Failed to extract first step with LLM",
                knowledge_doc=knowledge_doc,
                error=str(e)
            )
            return None


# 全局实例
_knowledge_reader: Optional[KnowledgeDocumentReader] = None


def get_knowledge_reader() -> KnowledgeDocumentReader:
    """获取知识文档读取器实例"""
    global _knowledge_reader
    if _knowledge_reader is None:
        _knowledge_reader = KnowledgeDocumentReader()
    return _knowledge_reader
