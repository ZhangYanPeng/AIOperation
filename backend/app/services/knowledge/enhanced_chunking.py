"""
优化的文档分块策略
支持语义完整性分块，针对不同文档类型采用专门的分块策略
"""
import re
import uuid
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import hashlib
from app.models.database.knowledge import ChunkType, KnowledgeCategory, AgentType
from app.core.logging import get_logger

logger = get_logger(__name__)


class ChunkingStrategy(str, Enum):
    """分块策略枚举"""
    SEMANTIC_STEP_CHUNKING = "semantic_step_chunking"          # 语义步骤分块
    ENDPOINT_BASED_CHUNKING = "endpoint_based_chunking"        # API端点分块
    PROBLEM_SOLUTION_CHUNKING = "problem_solution_chunking"    # 问题解决方案分块
    HIERARCHICAL_CHUNKING = "hierarchical_chunking"           # 层次化分块
    DEFAULT_SEMANTIC_CHUNKING = "default_semantic_chunking"    # 默认语义分块


@dataclass
class ChunkMetadata:
    """分块元数据"""
    chunk_type: ChunkType
    weight: float
    keywords: List[str]
    section_title: Optional[str] = None
    section_level: int = 0
    step_number: Optional[int] = None
    parent_section: Optional[str] = None
    related_chunks: List[str] = None
    quality_indicators: Dict[str, float] = None
    
    def __post_init__(self):
        if self.related_chunks is None:
            self.related_chunks = []
        if self.quality_indicators is None:
            self.quality_indicators = {}


@dataclass
class ProcessedChunk:
    """处理后的分块"""
    content: str
    chunk_hash: str
    metadata: ChunkMetadata
    token_count: int
    char_count: int
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "content": self.content,
            "chunk_hash": self.chunk_hash,
            "chunk_type": self.metadata.chunk_type.value,
            "weight": self.metadata.weight,
            "keywords": self.metadata.keywords,
            "section_title": self.metadata.section_title,
            "section_level": self.metadata.section_level,
            "step_number": self.metadata.step_number,
            "parent_section": self.metadata.parent_section,
            "related_chunks": self.metadata.related_chunks,
            "quality_indicators": self.metadata.quality_indicators,
            "token_count": self.token_count,
            "char_count": self.char_count
        }


class DocumentChunker:
    """文档分块器"""
    
    def __init__(self):
        self.strategy_handlers = {
            ChunkingStrategy.SEMANTIC_STEP_CHUNKING: self._semantic_step_chunking,
            ChunkingStrategy.ENDPOINT_BASED_CHUNKING: self._endpoint_based_chunking,
            ChunkingStrategy.PROBLEM_SOLUTION_CHUNKING: self._problem_solution_chunking,
            ChunkingStrategy.HIERARCHICAL_CHUNKING: self._hierarchical_chunking,
            ChunkingStrategy.DEFAULT_SEMANTIC_CHUNKING: self._default_semantic_chunking
        }
        
        # 分块策略选择规则
        self.strategy_selection_rules = {
            # 文档名称模式 -> 分块策略
            r'.*troubleshooting.*|.*故障.*|.*diagnosis.*|.*诊断.*': ChunkingStrategy.PROBLEM_SOLUTION_CHUNKING,
            r'.*api.*|.*interface.*|.*接口.*': ChunkingStrategy.ENDPOINT_BASED_CHUNKING,
            r'.*step.*|.*步骤.*|.*guide.*|.*指南.*|.*manual.*|.*手册.*': ChunkingStrategy.SEMANTIC_STEP_CHUNKING,
            r'.*analysis.*|.*分析.*|.*report.*|.*报告.*': ChunkingStrategy.HIERARCHICAL_CHUNKING,
        }
        
        # 内容模式匹配规则
        self.content_patterns = {
            'step_pattern': r'(?:步骤|step|操作)\s*[：:]\s*|^\s*\d+[\.、]\s*',
            'symptom_pattern': r'(?:故障现象|问题描述|症状|现象|问题表现)[：:]',
            'solution_pattern': r'(?:解决方案|解决方法|处理方式|修复步骤)[：:]',
            'api_pattern': r'(?:GET|POST|PUT|DELETE|PATCH)\s+/?[\w/\-{}]+|(?:接口|API)[：:]\s*/?[\w/\-]+',
            'code_pattern': r'```[\w]*\n.*?\n```|`[^`]+`',
            'warning_pattern': r'(?:注意|警告|提醒|重要)[：:]|⚠️|⛔|🚨'
        }
    
    def chunk_document(
        self,
        content: str,
        filename: str = "",
        category: Optional[KnowledgeCategory] = None,
        agent_type: Optional[AgentType] = None,
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
        strategy: Optional[ChunkingStrategy] = None
    ) -> List[ProcessedChunk]:
        """分块文档"""
        
        # 选择分块策略
        if strategy is None:
            strategy = self.select_chunking_strategy(filename, content, category, agent_type)
        
        logger.info(f"Using chunking strategy: {strategy} for document: {filename}")
        
        # 执行分块
        handler = self.strategy_handlers.get(strategy)
        if handler:
            return handler(content, filename, chunk_size, chunk_overlap, category, agent_type)
        else:
            logger.warning(f"Unknown chunking strategy: {strategy}, using default")
            return self._default_semantic_chunking(content, filename, chunk_size, chunk_overlap, category, agent_type)
    
    def select_chunking_strategy(
        self, 
        filename: str, 
        content: str,
        category: Optional[KnowledgeCategory] = None,
        agent_type: Optional[AgentType] = None
    ) -> ChunkingStrategy:
        """选择分块策略"""
        
        # 1. 根据智能体类型和分类选择
        if agent_type == AgentType.DIAGNOSIS or category == KnowledgeCategory.DIAGNOSIS_KNOWLEDGE:
            return ChunkingStrategy.PROBLEM_SOLUTION_CHUNKING
        elif agent_type == AgentType.EXECUTION or category == KnowledgeCategory.EXECUTION_KNOWLEDGE:
            return ChunkingStrategy.ENDPOINT_BASED_CHUNKING
        elif agent_type == AgentType.ANALYSIS or category == KnowledgeCategory.ANALYSIS_KNOWLEDGE:
            return ChunkingStrategy.HIERARCHICAL_CHUNKING
        
        # 2. 根据文件名模式选择
        filename_lower = filename.lower()
        for pattern, strategy in self.strategy_selection_rules.items():
            if re.search(pattern, filename_lower):
                return strategy
        
        # 3. 根据内容特征选择
        content_sample = content[:2000].lower()  # 取前2000字符作为样本
        
        # 检查是否包含步骤描述
        if re.search(self.content_patterns['step_pattern'], content_sample):
            return ChunkingStrategy.SEMANTIC_STEP_CHUNKING
        
        # 检查是否包含API描述
        if re.search(self.content_patterns['api_pattern'], content_sample):
            return ChunkingStrategy.ENDPOINT_BASED_CHUNKING
        
        # 检查是否包含故障诊断内容
        if (re.search(self.content_patterns['symptom_pattern'], content_sample) or 
            re.search(self.content_patterns['solution_pattern'], content_sample)):
            return ChunkingStrategy.PROBLEM_SOLUTION_CHUNKING
        
        # 默认使用语义分块
        return ChunkingStrategy.DEFAULT_SEMANTIC_CHUNKING
    
    def _semantic_step_chunking(self, content: str, filename: str, chunk_size: int, chunk_overlap: int, category: Optional[KnowledgeCategory], agent_type: Optional[AgentType]) -> List[ProcessedChunk]:
        """语义步骤分块 - 保持操作步骤的完整性"""
        chunks = []
        sections = self._parse_markdown_structure(content)
        step_pattern = re.compile(r'(步骤\s*[：:]\s*|^\s*\d+[\.、]\s*|Step\s+\d+[：:]?)', re.MULTILINE | re.IGNORECASE)
        
        step_number = 0
        for section in sections:
            section_content = section['content']
            section_title = section['title']
            section_level = section['level']
            
            steps = step_pattern.split(section_content)
            
            if len(steps) > 1:  # 包含步骤
                for i in range(1, len(steps), 2):
                    if i < len(steps):
                        step_header = steps[i] if i < len(steps) else ""
                        step_content = steps[i+1] if i+1 < len(steps) else ""
                        
                        full_step_content = f"{step_header}{step_content}".strip()
                        
                        if len(full_step_content) > 50:
                            step_number += 1
                            keywords = self._extract_keywords(full_step_content)
                            weight = self._calculate_step_weight(full_step_content)
                            
                            chunk = self._create_chunk(
                                content=full_step_content,
                                chunk_type=ChunkType.TROUBLESHOOTING_STEP,
                                weight=weight,
                                keywords=keywords,
                                section_title=section_title,
                                section_level=section_level,
                                step_number=step_number
                            )
                            chunks.append(chunk)
            else:
                # 根据内容类型分块
                if section_title and ('故障现象' in section_title or '问题描述' in section_title):
                    chunk = self._create_chunk(
                        content=section_content,
                        chunk_type=ChunkType.SYMPTOM_DESCRIPTION,
                        weight=1.2,
                        keywords=self._extract_keywords(section_content),
                        section_title=section_title,
                        section_level=section_level
                    )
                    chunks.append(chunk)
                elif section_title and ('解决方案' in section_title or '修复' in section_title):
                    chunk = self._create_chunk(
                        content=section_content,
                        chunk_type=ChunkType.SOLUTION,
                        weight=1.3,
                        keywords=self._extract_keywords(section_content),
                        section_title=section_title,
                        section_level=section_level
                    )
                    chunks.append(chunk)
                else:
                    sub_chunks = self._split_by_size(section_content, chunk_size, chunk_overlap)
                    for sub_content in sub_chunks:
                        if len(sub_content.strip()) > 100:
                            chunk = self._create_chunk(
                                content=sub_content,
                                chunk_type=ChunkType.DEFAULT_CHUNK,
                                weight=1.0,
                                keywords=self._extract_keywords(sub_content),
                                section_title=section_title,
                                section_level=section_level
                            )
                            chunks.append(chunk)
        
        return chunks
    
    def _endpoint_based_chunking(self, content: str, filename: str, chunk_size: int, chunk_overlap: int, category: Optional[KnowledgeCategory], agent_type: Optional[AgentType]) -> List[ProcessedChunk]:
        """API端点分块"""
        chunks = []
        
        api_pattern = re.compile(r'((?:GET|POST|PUT|DELETE|PATCH)\s+/?[\w/\-{}]+.*?)(?=(?:GET|POST|PUT|DELETE|PATCH)\s+/?[\w/\-{}]+|\Z)', re.DOTALL | re.IGNORECASE)
        chinese_api_pattern = re.compile(r'(接口[：:]\s*/?[\w/\-]+.*?)(?=接口[：:]|\Z)', re.DOTALL)
        
        api_matches = list(api_pattern.finditer(content))
        chinese_matches = list(chinese_api_pattern.finditer(content))
        all_matches = api_matches + chinese_matches
        
        if all_matches:
            for match in all_matches:
                api_content = match.group(1).strip()
                if len(api_content) > 100:
                    api_name = self._extract_api_name(api_content)
                    keywords = self._extract_keywords(api_content)
                    if api_name:
                        keywords.append(api_name)
                    
                    chunk = self._create_chunk(
                        content=api_content,
                        chunk_type=ChunkType.API_ENDPOINT,
                        weight=1.5,
                        keywords=keywords,
                        section_title=api_name
                    )
                    chunks.append(chunk)
        else:
            return self._default_semantic_chunking(content, filename, chunk_size, chunk_overlap, category, agent_type)
        
        return chunks
    
    def _problem_solution_chunking(self, content: str, filename: str, chunk_size: int, chunk_overlap: int, category: Optional[KnowledgeCategory], agent_type: Optional[AgentType]) -> List[ProcessedChunk]:
        """问题解决方案分块"""
        chunks = []
        sections = self._parse_markdown_structure(content)
        
        for section in sections:
            section_title = section['title'].lower() if section['title'] else ""
            section_content = section['content']
            
            if any(keyword in section_title for keyword in ['故障现象', '问题描述', '症状', '现象']):
                chunk = self._create_chunk(
                    content=section_content,
                    chunk_type=ChunkType.SYMPTOM_DESCRIPTION,
                    weight=1.2,
                    keywords=self._extract_keywords(section_content),
                    section_title=section['title'],
                    section_level=section['level']
                )
                chunks.append(chunk)
            elif any(keyword in section_title for keyword in ['排查', '检查', '诊断']):
                step_chunks = self._extract_troubleshooting_steps(section_content, section['title'])
                chunks.extend(step_chunks)
            elif any(keyword in section_title for keyword in ['解决方案', '解决方法', '修复']):
                chunk = self._create_chunk(
                    content=section_content,
                    chunk_type=ChunkType.SOLUTION,
                    weight=1.3,
                    keywords=self._extract_keywords(section_content),
                    section_title=section['title'],
                    section_level=section['level']
                )
                chunks.append(chunk)
            else:
                if len(section_content) > chunk_size:
                    sub_chunks = self._split_by_size(section_content, chunk_size, chunk_overlap)
                    for sub_content in sub_chunks:
                        chunk = self._create_chunk(
                            content=sub_content,
                            chunk_type=ChunkType.DEFAULT_CHUNK,
                            weight=1.0,
                            keywords=self._extract_keywords(sub_content),
                            section_title=section['title'],
                            section_level=section['level']
                        )
                        chunks.append(chunk)
                else:
                    chunk = self._create_chunk(
                        content=section_content,
                        chunk_type=ChunkType.DEFAULT_CHUNK,
                        weight=1.0,
                        keywords=self._extract_keywords(section_content),
                        section_title=section['title'],
                        section_level=section['level']
                    )
                    chunks.append(chunk)
        
        return chunks
    
    def _hierarchical_chunking(self, content: str, filename: str, chunk_size: int, chunk_overlap: int, category: Optional[KnowledgeCategory], agent_type: Optional[AgentType]) -> List[ProcessedChunk]:
        """层次化分块"""
        chunks = []
        sections = self._parse_markdown_structure(content)
        
        for section in sections:
            section_content = section['content']
            
            if len(section_content) <= chunk_size:
                chunk = self._create_chunk(
                    content=section_content,
                    chunk_type=ChunkType.DEFAULT_CHUNK,
                    weight=1.0 + (0.1 * (3 - section['level'])),
                    keywords=self._extract_keywords(section_content),
                    section_title=section['title'],
                    section_level=section['level']
                )
                chunks.append(chunk)
            else:
                sub_chunks = self._split_by_size(section_content, chunk_size, chunk_overlap)
                for i, sub_content in enumerate(sub_chunks):
                    chunk = self._create_chunk(
                        content=sub_content,
                        chunk_type=ChunkType.DEFAULT_CHUNK,
                        weight=1.0 + (0.1 * (3 - section['level'])),
                        keywords=self._extract_keywords(sub_content),
                        section_title=f"{section['title']} - Part {i+1}",
                        section_level=section['level'],
                        parent_section=section['title']
                    )
                    chunks.append(chunk)
        
        return chunks
    
    def _default_semantic_chunking(self, content: str, filename: str, chunk_size: int, chunk_overlap: int, category: Optional[KnowledgeCategory], agent_type: Optional[AgentType]) -> List[ProcessedChunk]:
        """默认语义分块"""
        chunks = []
        paragraphs = re.split(r'\n\s*\n', content)
        
        current_chunk = ""
        for paragraph in paragraphs:
            paragraph = paragraph.strip()
            if not paragraph:
                continue
            
            potential_chunk = current_chunk + "\n\n" + paragraph if current_chunk else paragraph
            
            if len(potential_chunk) <= chunk_size:
                current_chunk = potential_chunk
            else:
                if current_chunk:
                    chunk = self._create_chunk(
                        content=current_chunk,
                        chunk_type=ChunkType.DEFAULT_CHUNK,
                        weight=1.0,
                        keywords=self._extract_keywords(current_chunk)
                    )
                    chunks.append(chunk)
                
                if len(paragraph) <= chunk_size:
                    current_chunk = paragraph
                else:
                    sub_chunks = self._split_by_size(paragraph, chunk_size, chunk_overlap)
                    for sub_content in sub_chunks:
                        chunk = self._create_chunk(
                            content=sub_content,
                            chunk_type=ChunkType.DEFAULT_CHUNK,
                            weight=1.0,
                            keywords=self._extract_keywords(sub_content)
                        )
                        chunks.append(chunk)
                    current_chunk = ""
        
        if current_chunk:
            chunk = self._create_chunk(
                content=current_chunk,
                chunk_type=ChunkType.DEFAULT_CHUNK,
                weight=1.0,
                keywords=self._extract_keywords(current_chunk)
            )
            chunks.append(chunk)
        
        return chunks
    
    # 辅助方法
    def _parse_markdown_structure(self, content: str) -> List[Dict[str, Any]]:
        """解析Markdown结构"""
        sections = []
        lines = content.split('\n')
        current_section = {"title": None, "level": 0, "content": "", "start_line": 0}
        
        for i, line in enumerate(lines):
            header_match = re.match(r'^(#{1,6})\s+(.+)$', line.strip())
            if header_match:
                if current_section["content"].strip():
                    sections.append(current_section.copy())
                
                level = len(header_match.group(1))
                title = header_match.group(2).strip()
                current_section = {"title": title, "level": level, "content": "", "start_line": i}
            else:
                current_section["content"] += line + "\n"
        
        if current_section["content"].strip():
            sections.append(current_section)
        
        if not sections:
            sections.append({"title": "Document", "level": 1, "content": content, "start_line": 0})
        
        return sections
    
    def _extract_troubleshooting_steps(self, content: str, section_title: str) -> List[ProcessedChunk]:
        """提取排查步骤"""
        chunks = []
        step_pattern = re.compile(r'((?:步骤|Step)\s*\d+[：:].*?)(?=(?:步骤|Step)\s*\d+[：:]|\Z)', re.DOTALL | re.IGNORECASE)
        numbered_pattern = re.compile(r'(\d+[\.、]\s*.*?)(?=\d+[\.、]|\Z)', re.DOTALL)
        
        steps = step_pattern.findall(content)
        if not steps:
            steps = numbered_pattern.findall(content)
        
        for i, step_content in enumerate(steps):
            step_content = step_content.strip()
            if len(step_content) > 50:
                chunk = self._create_chunk(
                    content=step_content,
                    chunk_type=ChunkType.TROUBLESHOOTING_STEP,
                    weight=1.5,
                    keywords=self._extract_keywords(step_content),
                    section_title=section_title,
                    step_number=i + 1
                )
                chunks.append(chunk)
        
        return chunks
    
    def _extract_api_name(self, api_content: str) -> Optional[str]:
        """提取API名称"""
        http_match = re.search(r'(GET|POST|PUT|DELETE|PATCH)\s+(/?[\w/\-{}]+)', api_content, re.IGNORECASE)
        if http_match:
            return f"{http_match.group(1)} {http_match.group(2)}"
        
        chinese_match = re.search(r'接口[：:]\s*(/?[\w/\-]+)', api_content)
        if chinese_match:
            return chinese_match.group(1)
        
        return None
    
    def _extract_keywords(self, content: str) -> List[str]:
        """提取关键词"""
        keywords = []
        clean_content = re.sub(r'<[^>]+>', '', content)
        clean_content = re.sub(r'[#*`_\[\]()]', '', clean_content)
        
        tech_keywords = re.findall(r'\b(?:API|HTTP|GET|POST|PUT|DELETE|JSON|XML|URL|IP|DNS|TCP|UDP|SSL|TLS)\b', clean_content, re.IGNORECASE)
        keywords.extend([kw.upper() for kw in tech_keywords])
        
        chinese_keywords = re.findall(r'[\u4e00-\u9fff]{2,6}', clean_content)
        stop_words = {'我们', '可以', '需要', '应该', '这个', '那个', '如果', '因为', '所以', '然后', '接下来', '最后'}
        chinese_keywords = [kw for kw in chinese_keywords if kw not in stop_words and len(kw) >= 2]
        keywords.extend(chinese_keywords[:10])
        
        code_keywords = re.findall(r'\b\d+\b|\b[A-Z_]{3,}\b', clean_content)
        keywords.extend(code_keywords[:5])
        
        return list(set(keywords))
    
    def _calculate_step_weight(self, step_content: str) -> float:
        """计算步骤权重"""
        weight = 1.5
        important_keywords = ['检查', '验证', '确认', '测试', '执行', '运行', 'check', 'verify', 'test', 'execute', 'run']
        for keyword in important_keywords:
            if keyword in step_content.lower():
                weight += 0.1
        
        if re.search(self.content_patterns['warning_pattern'], step_content):
            weight += 0.2
        
        if re.search(self.content_patterns['code_pattern'], step_content):
            weight += 0.1
        
        return min(weight, 2.0)
    
    def _split_by_size(self, content: str, chunk_size: int, chunk_overlap: int) -> List[str]:
        """按大小分割内容"""
        if len(content) <= chunk_size:
            return [content]
        
        chunks = []
        start = 0
        
        while start < len(content):
            end = start + chunk_size
            
            if end >= len(content):
                chunks.append(content[start:])
                break
            
            split_point = end
            for i in range(end - 100, end):
                if i >= 0 and content[i] in '.。\n':
                    split_point = i + 1
                    break
            
            chunks.append(content[start:split_point])
            start = max(split_point - chunk_overlap, start + 1)
        
        return chunks
    
    def _create_chunk(
        self,
        content: str,
        chunk_type: ChunkType,
        weight: float,
        keywords: List[str],
        section_title: Optional[str] = None,
        section_level: int = 0,
        step_number: Optional[int] = None,
        parent_section: Optional[str] = None
    ) -> ProcessedChunk:
        """创建分块"""
        chunk_hash = hashlib.md5(content.encode('utf-8')).hexdigest()
        
        chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', content))
        english_words = len(re.findall(r'\b[a-zA-Z]+\b', content))
        token_count = chinese_chars + english_words
        
        metadata = ChunkMetadata(
            chunk_type=chunk_type,
            weight=weight,
            keywords=keywords,
            section_title=section_title,
            section_level=section_level,
            step_number=step_number,
            parent_section=parent_section
        )
        
        return ProcessedChunk(
            content=content,
            chunk_hash=chunk_hash,
            metadata=metadata,
            token_count=token_count,
            char_count=len(content)
        )


# 全局实例
_document_chunker: Optional[DocumentChunker] = None

def get_document_chunker() -> DocumentChunker:
    """获取文档分块器实例"""
    global _document_chunker
    if _document_chunker is None:
        _document_chunker = DocumentChunker()
    return _document_chunker