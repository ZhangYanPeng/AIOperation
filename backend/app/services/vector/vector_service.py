"""
<<<<<<< HEAD
增强向量服务
支持多维度相似度计算和知识图谱关联
"""
import asyncio
import numpy as np
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import json
import time
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.feature_extraction.text import TfidfVectorizer
from app.services.vector.chroma_client import get_chroma_client
from app.core.logging import get_logger

logger = get_logger(__name__)


class SimilarityMetric(str, Enum):
    """相似度计算方法"""
    COSINE = "cosine"  # 余弦相似度
    EUCLIDEAN = "euclidean"  # 欧几里得距离
    MANHATTAN = "manhattan"  # 曼哈顿距离
    SEMANTIC = "semantic"  # 语义相似度
    HYBRID = "hybrid"  # 混合相似度


class KnowledgeType(str, Enum):
    """知识类型"""
    TROUBLESHOOTING = "troubleshooting"
    INTERFACE = "interface"
    BEST_PRACTICE = "best_practice"
    CASE_STUDY = "case_study"
    PROCEDURE = "procedure"
    FAQ = "faq"


@dataclass
class KnowledgeNode:
    """知识图谱节点"""
    id: str
    content: str
    knowledge_type: KnowledgeType
    metadata: Dict[str, Any]
    relationships: List[str]  # 关联节点ID列表
    embedding: Optional[List[float]] = None
    

@dataclass
class SearchResult:
    """搜索结果"""
    id: str
    content: str
    score: float
    metadata: Dict[str, Any]
    knowledge_type: KnowledgeType
    relationships: List[str]
    similarity_breakdown: Dict[str, float]  # 各维度相似度分解


class EnhancedVectorService:
    """增强向量服务
    
    支持功能：
    1. 多维度相似度计算
    2. 知识图谱关联
    3. 语义增强检索
    4. 上下文感知搜索
    5. 知识质量评估
    """
    
    def __init__(self):
        self.chroma_client = None
        self.tfidf_vectorizer = TfidfVectorizer(max_features=1000, stop_words='english')
        self.knowledge_graph = {}  # 知识图谱存储
        self.relationship_cache = {}  # 关系缓存
        self._initialized = False
        
    async def initialize(self):
        """初始化向量服务"""
        if self._initialized:
            return
            
        try:
            self.chroma_client = await get_chroma_client()
            await self._build_knowledge_graph()
            self._initialized = True
            logger.info("Enhanced vector service initialized successfully")
        except Exception as e:
            logger.error("Failed to initialize enhanced vector service", error=str(e))
            raise
    
    async def _build_knowledge_graph(self):
        """构建知识图谱"""
        try:
            # 从向量数据库获取所有文档
            all_docs = await self.chroma_client.search_by_metadata(
                where={},
                n_results=10000
            )
            
            # 构建知识节点
            for i, doc in enumerate(all_docs.get('documents', [])):
                doc_id = all_docs['ids'][i]
                metadata = all_docs['metadatas'][i]
                
                knowledge_type = KnowledgeType(metadata.get('category', 'troubleshooting'))
                
                node = KnowledgeNode(
                    id=doc_id,
                    content=doc,
                    knowledge_type=knowledge_type,
                    metadata=metadata,
                    relationships=[]
                )
                
                self.knowledge_graph[doc_id] = node
            
            # 计算关联关系
            await self._compute_relationships()
            
            logger.info("Knowledge graph built", 
                       nodes_count=len(self.knowledge_graph),
                       relationships_count=sum(len(node.relationships) for node in self.knowledge_graph.values()))
        
        except Exception as e:
            logger.error("Failed to build knowledge graph", error=str(e))
    
    async def _compute_relationships(self):
        """计算知识节点间的关联关系"""
        try:
            nodes = list(self.knowledge_graph.values())
            
            # 提取所有文档内容用于TF-IDF计算
            documents = [node.content for node in nodes]
            
            if not documents:
                return
            
            # 计算TF-IDF向量
            tfidf_matrix = self.tfidf_vectorizer.fit_transform(documents)
            
            # 计算余弦相似度矩阵
            similarity_matrix = cosine_similarity(tfidf_matrix)
            
            # 为每个节点找到相关联的节点
            for i, node in enumerate(nodes):
                similarities = similarity_matrix[i]
                
                # 找到相似度超过阈值的节点
                related_indices = np.where(similarities > 0.3)[0]
                
                # 排除自身，按相似度排序
                related_indices = related_indices[related_indices != i]
                related_scores = similarities[related_indices]
                
                # 按相似度降序排序
                sorted_indices = related_indices[np.argsort(related_scores)[::-1]]
                
                # 取前5个最相关的节点
                top_related = sorted_indices[:5]
                node.relationships = [nodes[j].id for j in top_related]
        
        except Exception as e:
            logger.error("Failed to compute relationships", error=str(e))
    
    async def search(
        self,
        query: str,
        top_k: int = 10,
        threshold: float = 0.7,
        similarity_metric: SimilarityMetric = SimilarityMetric.HYBRID,
        filters: Optional[Dict[str, Any]] = None,
        include_relationships: bool = True
    ) -> List[SearchResult]:
        """增强搜索功能"""
        await self.initialize()
        
        try:
            # 1. 基础向量搜索
            vector_results = await self.chroma_client.search_similar(
                query=query,
                n_results=top_k * 2,  # 获取更多候选结果
                where=filters
            )
            
            # 2. 多维度相似度计算
            enhanced_results = []
            
            for i, doc in enumerate(vector_results['documents']):
                doc_id = vector_results['ids'][i]
                metadata = vector_results['metadatas'][i]
                vector_distance = vector_results['distances'][i]
                
                # 计算多维度相似度
                similarity_scores = await self._calculate_multi_dimensional_similarity(
                    query, doc, metadata, similarity_metric
                )
                
                # 综合评分
                final_score = self._combine_similarity_scores(similarity_scores, similarity_metric)
                
                if final_score >= threshold:
                    # 获取关联关系
                    relationships = []
                    if include_relationships and doc_id in self.knowledge_graph:
                        relationships = self.knowledge_graph[doc_id].relationships
                    
                    result = SearchResult(
                        id=doc_id,
                        content=doc,
                        score=final_score,
                        metadata=metadata,
                        knowledge_type=KnowledgeType(metadata.get('category', 'troubleshooting')),
                        relationships=relationships,
                        similarity_breakdown=similarity_scores
                    )
                    
                    enhanced_results.append(result)
            
            # 3. 按综合评分排序
            enhanced_results.sort(key=lambda x: x.score, reverse=True)
            
            # 4. 返回top_k结果
            return enhanced_results[:top_k]
            
        except Exception as e:
            logger.error("Enhanced search failed", error=str(e))
            return []
    
    async def _calculate_multi_dimensional_similarity(
        self,
        query: str,
        document: str,
        metadata: Dict[str, Any],
        similarity_metric: SimilarityMetric
    ) -> Dict[str, float]:
        """计算多维度相似度"""
        scores = {}
        
        try:
            # 1. 语义相似度（基于向量距离）
            query_embedding = self.chroma_client.generate_embeddings([query])[0]
            doc_embedding = self.chroma_client.generate_embeddings([document])[0]
            
            semantic_score = float(cosine_similarity(
                [query_embedding], [doc_embedding]
            )[0][0])
            scores['semantic'] = semantic_score
            
            # 2. 词汇相似度（基于TF-IDF）
            try:
                tfidf_matrix = self.tfidf_vectorizer.transform([query, document])
                lexical_score = float(cosine_similarity(
                    tfidf_matrix[0:1], tfidf_matrix[1:2]
                )[0][0])
            except:
                lexical_score = 0.0
            scores['lexical'] = lexical_score
            
            # 3. 结构相似度（基于元数据匹配）
            structural_score = self._calculate_structural_similarity(query, metadata)
            scores['structural'] = structural_score
            
            # 4. 上下文相似度（基于知识类型和标签）
            contextual_score = self._calculate_contextual_similarity(query, metadata)
            scores['contextual'] = contextual_score
            
            # 5. 时效性评分
            temporal_score = self._calculate_temporal_relevance(metadata)
            scores['temporal'] = temporal_score
            
        except Exception as e:
            logger.error("Failed to calculate multi-dimensional similarity", error=str(e))
            # 返回默认分数
            scores = {
                'semantic': 0.0,
                'lexical': 0.0,
                'structural': 0.0,
                'contextual': 0.0,
                'temporal': 0.5
            }
        
        return scores
    
    def _calculate_structural_similarity(self, query: str, metadata: Dict[str, Any]) -> float:
        """计算结构相似度"""
        score = 0.0
        
        # 检查标题匹配
        title = metadata.get('title', '').lower()
        if title and any(word in title for word in query.lower().split()):
            score += 0.3
        
        # 检查标签匹配
        tags = metadata.get('tags', [])
        if isinstance(tags, list):
            query_words = set(query.lower().split())
            tag_words = set(' '.join(tags).lower().split())
            if query_words & tag_words:
                score += 0.2
        
        # 检查类别匹配
        category = metadata.get('category', '').lower()
        if category and category in query.lower():
            score += 0.3
        
        return min(score, 1.0)
    
    def _calculate_contextual_similarity(self, query: str, metadata: Dict[str, Any]) -> float:
        """计算上下文相似度"""
        score = 0.0
        
        # 难度级别匹配
        difficulty = metadata.get('difficulty', 'medium')
        if 'simple' in query.lower() and difficulty == 'easy':
            score += 0.2
        elif 'complex' in query.lower() and difficulty == 'hard':
            score += 0.2
        
        # 应用场景匹配
        scenario = metadata.get('scenario', []) 
        if isinstance(scenario, list):
            for scene in scenario:
                if scene.lower() in query.lower():
                    score += 0.15
        
        # 优先级匹配
        priority = metadata.get('priority', 'medium')
        if 'urgent' in query.lower() and priority == 'high':
            score += 0.3
        
        return min(score, 1.0)
    
    def _calculate_temporal_relevance(self, metadata: Dict[str, Any]) -> float:
        """计算时效性评分"""
        try:
            update_time = metadata.get('updated_at')
            if not update_time:
                return 0.5  # 默认评分
            
            # 计算距离现在的时间（月为单位）
            current_time = time.time()
            time_diff = (current_time - update_time) / (30 * 24 * 3600)  # 转换为月
            
            # 时效性衰减函数
            if time_diff <= 1:  # 1个月内
                return 1.0
            elif time_diff <= 6:  # 6个月内
                return 0.8
            elif time_diff <= 12:  # 1年内
                return 0.6
            else:  # 1年以上
                return 0.4
        except Exception as e:
            logger.error("Failed to calculate temporal relevance", error=str(e))
            return 0.5  # 默认评分
    
    def _combine_similarity_scores(
        self, 
        scores: Dict[str, float], 
        similarity_metric: SimilarityMetric
    ) -> float:
        """组合各维度相似度得分"""
        if similarity_metric == SimilarityMetric.SEMANTIC:
            return scores.get('semantic', 0.0)
        elif similarity_metric == SimilarityMetric.COSINE:
            return scores.get('lexical', 0.0)
        elif similarity_metric == SimilarityMetric.HYBRID:
            # 混合评分：加权平均
            weights = {
                'semantic': 0.35,
                'lexical': 0.25,
                'structural': 0.15,
                'contextual': 0.15,
                'temporal': 0.10
            }
            
            total_score = 0.0
            for dimension, weight in weights.items():
                total_score += scores.get(dimension, 0.0) * weight
            
            return total_score
        else:
            # 默认返回语义相似度
            return scores.get('semantic', 0.0)
    
    async def get_related_knowledge(
        self, 
        knowledge_id: str, 
        max_depth: int = 2
    ) -> List[KnowledgeNode]:
        """获取关联知识"""
        await self.initialize()
        
        if knowledge_id not in self.knowledge_graph:
            return []
        
        visited = set()
        related_nodes = []
        
        def dfs(node_id: str, depth: int):
            if depth > max_depth or node_id in visited:
                return
            
            visited.add(node_id)
            
            if node_id in self.knowledge_graph:
                node = self.knowledge_graph[node_id]
                if depth > 0:  # 不包含起始节点
                    related_nodes.append(node)
                
                # 递归查找关联节点
                for related_id in node.relationships:
                    dfs(related_id, depth + 1)
        
        dfs(knowledge_id, 0)
        return related_nodes
    
    async def add_document(
        self,
        document_id: str,
        content: str,
        metadata: Dict[str, Any],
        knowledge_type: KnowledgeType = KnowledgeType.TROUBLESHOOTING
    ) -> bool:
        """添加文档并更新知识图谱"""
        await self.initialize()
        
        try:
            # 添加到向量数据库
            await self.chroma_client.add_documents(
                documents=[content],
                metadatas=[metadata],
                ids=[document_id]
            )
            
            # 添加到知识图谱
            node = KnowledgeNode(
                id=document_id,
                content=content,
                knowledge_type=knowledge_type,
                metadata=metadata,
                relationships=[]
            )
            
            self.knowledge_graph[document_id] = node
            
            # 重新计算关联关系（可选，根据性能需求决定）
            # await self._compute_relationships()
            
            return True
            
        except Exception as e:
            logger.error("Failed to add document", error=str(e))
            return False
    
    async def evaluate_knowledge_quality(
        self, 
        knowledge_id: str
    ) -> Dict[str, Any]:
        """评估知识质量"""
        await self.initialize()
        
        if knowledge_id not in self.knowledge_graph:
            return {"error": "Knowledge not found"}
        
        node = self.knowledge_graph[knowledge_id]
        
        evaluation = {
            "knowledge_id": knowledge_id,
            "completeness_score": self._evaluate_completeness(node),
            "accuracy_score": self._evaluate_accuracy(node),
            "relevance_score": self._evaluate_relevance(node),
            "timeliness_score": self._calculate_temporal_relevance(node.metadata),
            "connectivity_score": self._evaluate_connectivity(node),
            "overall_score": 0.0,
            "recommendations": []
        }
        
        # 计算综合评分
        scores = [v for k, v in evaluation.items() if k.endswith('_score') and k != 'overall_score']
        evaluation["overall_score"] = sum(scores) / len(scores) if scores else 0.0
        
        # 生成改进建议
        evaluation["recommendations"] = self._generate_improvement_recommendations(evaluation)
        
        return evaluation
    
    def _evaluate_completeness(self, node: KnowledgeNode) -> float:
        """评估完整性"""
        content = node.content
        metadata = node.metadata
        
        score = 0.0
        
        # 内容长度评估
        if len(content) > 500:
            score += 0.3
        elif len(content) > 200:
            score += 0.2
        
        # 元数据完整性
        required_fields = ['title', 'category', 'tags', 'difficulty']
        present_fields = sum(1 for field in required_fields if field in metadata)
        score += (present_fields / len(required_fields)) * 0.4
        
        # 结构化程度（是否有步骤、示例等）
        structure_keywords = ['步骤', '示例', '注意', '说明', 'step', 'example']
        if any(keyword in content.lower() for keyword in structure_keywords):
            score += 0.3
        
        return min(score, 1.0)
    
    def _evaluate_accuracy(self, node: KnowledgeNode) -> float:
        """评估准确性（基于反馈和使用情况）"""
        metadata = node.metadata
        
        # 从元数据获取反馈信息
        positive_feedback = metadata.get('positive_feedback', 0)
        negative_feedback = metadata.get('negative_feedback', 0)
        total_feedback = positive_feedback + negative_feedback
        
        if total_feedback == 0:
            return 0.7  # 默认分数
        
        accuracy_score = positive_feedback / total_feedback
        return accuracy_score
    
    def _evaluate_relevance(self, node: KnowledgeNode) -> float:
        """评估相关性"""
        metadata = node.metadata
        
        # 基于访问频率
        access_count = metadata.get('access_count', 0)
        if access_count > 50:
            return 1.0
        elif access_count > 20:
            return 0.8
        elif access_count > 5:
            return 0.6
        else:
            return 0.4
    
    def _evaluate_connectivity(self, node: KnowledgeNode) -> float:
        """评估连通性（在知识图谱中的重要性）"""
        relationship_count = len(node.relationships)
        
        if relationship_count >= 5:
            return 1.0
        elif relationship_count >= 3:
            return 0.8
        elif relationship_count >= 1:
            return 0.6
        else:
            return 0.3
    
    def _generate_improvement_recommendations(self, evaluation: Dict[str, Any]) -> List[str]:
        """生成改进建议"""
        recommendations = []
        
        if evaluation['completeness_score'] < 0.7:
            recommendations.append("建议补充更详细的内容和示例")
        
        if evaluation['accuracy_score'] < 0.8:
            recommendations.append("建议验证和更新过时信息")
        
        if evaluation['relevance_score'] < 0.6:
            recommendations.append("建议优化关键词和分类以提高可发现性")
        
        if evaluation['connectivity_score'] < 0.5:
            recommendations.append("建议建立与相关知识的关联")
        
        if evaluation['timeliness_score'] < 0.6:
            recommendations.append("建议更新内容以保持时效性")
        
        return recommendations
=======
简化的向量服务
"""
from typing import Optional


class VectorService:
    """简化的向量服务"""
    
    def __init__(self):
        pass
>>>>>>> f940991654d19faf55063af75fb704a4278907c8


# 全局VectorService实例
_vector_service: Optional[EnhancedVectorService] = None


async def get_vector_service() -> EnhancedVectorService:
    """获取向量服务实例"""
    global _vector_service
    if _vector_service is None:
        _vector_service = EnhancedVectorService()
        await _vector_service.initialize()
    return _vector_service
