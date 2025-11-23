"""
分类强制约束的检索接口
实现智能体专属知识库检索，严格限制跨分类访问
"""
import time
from typing import Dict, List, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.database import get_session
from app.models.database.knowledge import AgentType, KnowledgeCategory
from app.services.knowledge.agent_category_service import get_agent_category_service
from app.services.vector.vector_service import get_vector_service
from app.core.logging import get_logger

logger = get_logger(__name__)

router = APIRouter()


class AgentSearchRequest(BaseModel):
    """智能体搜索请求模型"""
    agent_type: AgentType = Field(..., description="智能体类型")
    query: str = Field(..., min_length=1, max_length=500, description="搜索查询")
    top_k: int = Field(default=10, ge=1, le=50, description="返回结果数量")
    threshold: float = Field(default=0.7, ge=0.0, le=1.0, description="相似度阈值")
    session_id: Optional[str] = Field(default=None, description="会话ID")
    include_metadata: bool = Field(default=True, description="是否包含元数据")


class AgentSearchResult(BaseModel):
    """智能体搜索结果模型"""
    chunk_id: str
    content: str
    score: float
    chunk_type: str
    document_id: str
    metadata: Dict[str, Any]
    weight: float
    keywords: List[str]


class AgentSearchResponse(BaseModel):
    """智能体搜索响应模型"""
    agent_type: str
    query: str
    allowed_categories: List[str]
    results: List[AgentSearchResult]
    total_count: int
    search_time_ms: int
    restrictions_applied: Dict[str, Any]
    validation_info: Dict[str, Any]


class CategoryRestrictedVectorService:
    """分类限制的向量服务"""
    
    def __init__(self):
        self.agent_category_service = get_agent_category_service()
        self.vector_service = None
    
    async def initialize(self):
        """初始化服务"""
        if self.vector_service is None:
            self.vector_service = await get_vector_service()
            await self.agent_category_service.initialize_default_mappings()
    
    async def agent_restricted_search(
        self,
        agent_type: AgentType,
        query: str,
        top_k: int = 10,
        threshold: float = 0.7,
        session_id: Optional[str] = None,
        include_metadata: bool = True
    ) -> Dict[str, Any]:
        """执行智能体限制的搜索"""
        await self.initialize()
        
        start_time = time.time()
        
        # 1. 验证搜索请求
        validation_result = await self.agent_category_service.validate_search_request(
            agent_type=agent_type,
            query=query,
            category_filter=None
        )
        
        if not validation_result["valid"]:
            raise HTTPException(
                status_code=400, 
                detail=f"Search validation failed: {validation_result['errors']}"
            )
        
        # 2. 获取允许的分类
        allowed_categories = validation_result["filtered_categories"]
        if not allowed_categories:
            return {
                "agent_type": agent_type.value,
                "query": query,
                "allowed_categories": [],
                "results": [],
                "total_count": 0,
                "search_time_ms": 0,
                "restrictions_applied": validation_result["restrictions"],
                "validation_info": validation_result,
                "error": "No allowed categories found for this agent type"
            }
        
        # 3. 应用搜索限制
        restrictions = validation_result["restrictions"]
        effective_top_k = min(top_k, restrictions.get("max_results", top_k))
        effective_threshold = max(threshold, restrictions.get("min_score", threshold))
        
        # 4. 构建分类过滤条件
        search_filters = {
            "category": {"$in": allowed_categories}
        }
        
        # 5. 添加分块类型过滤（如果有限制）
        allowed_chunk_types = restrictions.get("chunk_types")
        if allowed_chunk_types:
            search_filters["chunk_type"] = {"$in": allowed_chunk_types}
        
        try:
            # 6. 执行向量搜索
            search_results = await self.vector_service.search(
                query=query,
                top_k=effective_top_k * 2,  # 获取更多候选，然后过滤
                threshold=effective_threshold,
                filters=search_filters
            )
            
            # 7. 进一步过滤和排序结果
            filtered_results = self._filter_and_rank_results(
                search_results, 
                agent_type,
                allowed_categories,
                restrictions,
                effective_top_k
            )
            
            search_time_ms = int((time.time() - start_time) * 1000)
            
            # 8. 记录搜索日志
            await self.agent_category_service.log_search_request(
                session_id=session_id,
                agent_type=agent_type,
                query=query,
                category_filter=allowed_categories,
                results_count=len(filtered_results),
                search_time_ms=search_time_ms,
                success=True
            )
            
            return {
                "agent_type": agent_type.value,
                "query": query,
                "allowed_categories": allowed_categories,
                "results": filtered_results,
                "total_count": len(filtered_results),
                "search_time_ms": search_time_ms,
                "restrictions_applied": restrictions,
                "validation_info": validation_result
            }
            
        except Exception as e:
            search_time_ms = int((time.time() - start_time) * 1000)
            
            # 记录失败日志
            await self.agent_category_service.log_search_request(
                session_id=session_id,
                agent_type=agent_type,
                query=query,
                category_filter=allowed_categories,
                results_count=0,
                search_time_ms=search_time_ms,
                success=False,
                error_message=str(e)
            )
            
            logger.error(f"Agent restricted search failed: {e}", 
                        agent_type=agent_type, query=query)
            raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")
    
    def _filter_and_rank_results(
        self,
        search_results: List[Dict[str, Any]],
        agent_type: AgentType,
        allowed_categories: List[str],
        restrictions: Dict[str, Any],
        top_k: int
    ) -> List[Dict[str, Any]]:
        """过滤和排序搜索结果"""
        
        filtered_results = []
        
        for result in search_results:
            metadata = result.get("metadata", {})
            
            # 严格检查分类限制
            result_category = metadata.get("category")
            if result_category not in allowed_categories:
                continue
            
            # 检查分块类型限制
            allowed_chunk_types = restrictions.get("chunk_types")
            if allowed_chunk_types:
                chunk_type = metadata.get("chunk_type")
                if chunk_type not in allowed_chunk_types:
                    continue
            
            # 应用智能体特定的加权
            score = result.get("score", 0.0)
            weight = metadata.get("weight", 1.0)
            
            # 智能体类型匹配加权
            if metadata.get("agent_type") == agent_type.value:
                weight *= 1.2
            
            # 计算最终评分
            final_score = score * weight
            
            filtered_results.append({
                "chunk_id": result.get("id", ""),
                "content": result.get("content", ""),
                "score": final_score,
                "original_score": score,
                "chunk_type": metadata.get("chunk_type", ""),
                "document_id": metadata.get("document_id", ""),
                "metadata": metadata,
                "weight": weight,
                "keywords": metadata.get("keywords", [])
            })
        
        # 按最终评分排序
        filtered_results.sort(key=lambda x: x["score"], reverse=True)
        
        # 返回top_k结果
        return filtered_results[:top_k]
    
    async def validate_agent_access(
        self,
        agent_type: AgentType,
        category: str
    ) -> bool:
        """验证智能体是否可以访问指定分类"""
        try:
            allowed_categories = await self.agent_category_service.get_allowed_categories(agent_type)
            allowed_category_strs = [cat.value for cat in allowed_categories]
            return category in allowed_category_strs
        except Exception as e:
            logger.error(f"Failed to validate agent access: {e}")
            return False
    
    async def get_agent_search_stats(self, agent_type: AgentType) -> Dict[str, Any]:
        """获取智能体搜索统计信息"""
        try:
            # 这里可以添加更详细的统计逻辑
            allowed_categories = await self.agent_category_service.get_allowed_categories(agent_type)
            restrictions = await self.agent_category_service.get_search_restrictions(agent_type)
            
            return {
                "agent_type": agent_type.value,
                "allowed_categories": [cat.value for cat in allowed_categories],
                "search_restrictions": restrictions,
                "category_count": len(allowed_categories)
            }
        except Exception as e:
            logger.error(f"Failed to get agent search stats: {e}")
            return {"error": str(e)}


# 全局服务实例
_category_restricted_service: Optional[CategoryRestrictedVectorService] = None


def get_category_restricted_service() -> CategoryRestrictedVectorService:
    """获取分类限制的向量服务实例"""
    global _category_restricted_service
    if _category_restricted_service is None:
        _category_restricted_service = CategoryRestrictedVectorService()
    return _category_restricted_service


# API路由定义

@router.post("/agent-search", response_model=Dict[str, Any])
async def agent_restricted_search(
    request: AgentSearchRequest,
    service: CategoryRestrictedVectorService = Depends(get_category_restricted_service),
    db: AsyncSession = Depends(get_session)
):
    """智能体限制的知识库搜索"""
    try:
        result = await service.agent_restricted_search(
            agent_type=request.agent_type,
            query=request.query,
            top_k=request.top_k,
            threshold=request.threshold,
            session_id=request.session_id,
            include_metadata=request.include_metadata
        )
        
        return {
            "code": 200,
            "message": "Search completed successfully",
            "data": result
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Agent search API failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/agent-categories/{agent_type}")
async def get_agent_allowed_categories(
    agent_type: AgentType,
    service: CategoryRestrictedVectorService = Depends(get_category_restricted_service),
    db: AsyncSession = Depends(get_session)
):
    """获取智能体允许访问的分类"""
    try:
        stats = await service.get_agent_search_stats(agent_type)
        
        return {
            "code": 200,
            "message": "Success",
            "data": stats
        }
        
    except Exception as e:
        logger.error(f"Failed to get agent categories: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/validate-access")
async def validate_agent_category_access(
    agent_type: AgentType = Query(..., description="智能体类型"),
    category: str = Query(..., description="要验证的分类"),
    service: CategoryRestrictedVectorService = Depends(get_category_restricted_service),
    db: AsyncSession = Depends(get_session)
):
    """验证智能体分类访问权限"""
    try:
        has_access = await service.validate_agent_access(agent_type, category)
        
        return {
            "code": 200,
            "message": "Validation completed",
            "data": {
                "agent_type": agent_type.value,
                "category": category,
                "has_access": has_access
            }
        }
        
    except Exception as e:
        logger.error(f"Access validation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/search-restrictions/{agent_type}")
async def get_agent_search_restrictions(
    agent_type: AgentType,
    service: CategoryRestrictedVectorService = Depends(get_category_restricted_service),
    db: AsyncSession = Depends(get_session)
):
    """获取智能体搜索限制"""
    try:
        agent_service = get_agent_category_service()
        restrictions = await agent_service.get_search_restrictions(agent_type)
        
        return {
            "code": 200,
            "message": "Success",
            "data": {
                "agent_type": agent_type.value,
                "restrictions": restrictions
            }
        }
        
    except Exception as e:
        logger.error(f"Failed to get search restrictions: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# 批量搜索接口
class BatchAgentSearchRequest(BaseModel):
    """批量智能体搜索请求"""
    searches: List[AgentSearchRequest] = Field(..., max_items=10, description="搜索请求列表")


@router.post("/agent-search/batch", response_model=Dict[str, Any])
async def batch_agent_search(
    request: BatchAgentSearchRequest,
    service: CategoryRestrictedVectorService = Depends(get_category_restricted_service),
    db: AsyncSession = Depends(get_session)
):
    """批量智能体搜索"""
    try:
        results = []
        
        for search_request in request.searches:
            try:
                result = await service.agent_restricted_search(
                    agent_type=search_request.agent_type,
                    query=search_request.query,
                    top_k=search_request.top_k,
                    threshold=search_request.threshold,
                    session_id=search_request.session_id,
                    include_metadata=search_request.include_metadata
                )
                results.append({
                    "success": True,
                    "result": result
                })
            except Exception as e:
                results.append({
                    "success": False,
                    "error": str(e),
                    "agent_type": search_request.agent_type.value,
                    "query": search_request.query
                })
        
        return {
            "code": 200,
            "message": f"Batch search completed, {len(results)} requests processed",
            "data": {
                "results": results,
                "total_requests": len(request.searches),
                "successful_requests": len([r for r in results if r["success"]])
            }
        }
        
    except Exception as e:
        logger.error(f"Batch agent search failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# 智能体搜索统计接口
@router.get("/search-stats")
async def get_search_statistics(
    agent_type: Optional[AgentType] = Query(None, description="智能体类型筛选"),
    limit: int = Query(100, ge=1, le=1000, description="返回记录数"),
    db: AsyncSession = Depends(get_session)
):
    """获取搜索统计信息"""
    try:
        # 这里可以添加从数据库查询搜索日志的逻辑
        # 现在返回一个基本的统计信息
        stats = {
            "total_searches": 0,
            "agent_type_breakdown": {},
            "average_search_time": 0,
            "success_rate": 0.0
        }
        
        if agent_type:
            service = get_category_restricted_service()
            agent_stats = await service.get_agent_search_stats(agent_type)
            stats["agent_specific"] = agent_stats
        
        return {
            "code": 200,
            "message": "Success",
            "data": stats
        }
        
    except Exception as e:
        logger.error(f"Failed to get search statistics: {e}")
        raise HTTPException(status_code=500, detail=str(e))