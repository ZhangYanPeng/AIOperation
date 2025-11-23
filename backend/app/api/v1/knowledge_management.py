"""
知识库管理API接口（简化版）

提供知识库的完整管理功能，包括：
1. 知识分类管理
2. 知识项CRUD操作
3. 知识搜索和推荐
4. 知识反馈和评价
5. 知识质量分析
"""

from fastapi import APIRouter, HTTPException, Query, Path, UploadFile, File
from fastapi.responses import JSONResponse
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from datetime import datetime
import logging
from enum import Enum

logger = logging.getLogger(__name__)

# 创建路由器
router = APIRouter(prefix="/api/v1/knowledge", tags=["knowledge-management"])


class ContentType(str, Enum):
    """内容类型枚举"""
    MARKDOWN = "markdown"
    JSON = "json"
    TEXT = "text"
    HTML = "html"


class ReviewStatus(str, Enum):
    """审核状态枚举"""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


# Pydantic模型定义
class KnowledgeCategoryRequest(BaseModel):
    """知识分类请求"""
    category_name: str = Field(..., min_length=1, max_length=100)
    parent_id: Optional[str] = None
    description: Optional[str] = None
    color: Optional[str] = Field(None, regex=r"^#[0-9A-Fa-f]{6}$")
    icon: Optional[str] = None
    sort_order: int = Field(default=0, ge=0)


class KnowledgeItemRequest(BaseModel):
    """知识项请求"""
    title: str = Field(..., min_length=1, max_length=200)
    content: str = Field(..., min_length=1)
    content_type: ContentType = ContentType.MARKDOWN
    category_id: Optional[str] = None
    tags: List[str] = []
    keywords: Optional[str] = None
    priority: int = Field(default=5, ge=1, le=10)
    source: str = "manual"
    author: Optional[str] = None


class KnowledgeSearchRequest(BaseModel):
    """知识搜索请求"""
    query: str = Field(..., min_length=1)
    category_id: Optional[str] = None
    tags: List[str] = []
    content_type: Optional[ContentType] = None
    min_quality_score: float = Field(default=0.0, ge=0.0, le=1.0)
    limit: int = Field(default=20, ge=1, le=100)


class KnowledgeFeedbackRequest(BaseModel):
    """知识反馈请求"""
    knowledge_id: str
    feedback_type: str = Field(..., regex="^(quality|relevance|effectiveness|completeness)$")
    rating: float = Field(..., ge=1.0, le=5.0)
    comment: Optional[str] = None
    user_id: str
    session_id: Optional[str] = None


# 响应模型
class KnowledgeCategoryResponse(BaseModel):
    """知识分类响应"""
    id: str
    category_name: str
    parent_id: Optional[str]
    description: Optional[str]
    color: Optional[str]
    icon: Optional[str]
    sort_order: int
    is_active: bool
    children_count: int
    knowledge_count: int
    created_at: datetime
    updated_at: datetime


class KnowledgeItemResponse(BaseModel):
    """知识项响应"""
    id: str
    title: str
    content: str
    content_type: ContentType
    category_id: Optional[str]
    category_name: Optional[str]
    tags: List[str]
    keywords: Optional[str]
    priority: int
    confidence_score: float
    quality_score: float
    usage_count: int
    positive_feedback_count: int
    negative_feedback_count: int
    average_rating: float
    source: str
    author: Optional[str]
    reviewer: Optional[str]
    review_status: ReviewStatus
    is_active: bool
    created_at: datetime
    updated_at: datetime
    last_used_at: Optional[datetime]


class KnowledgeSearchResponse(BaseModel):
    """知识搜索响应"""
    items: List[KnowledgeItemResponse]
    total_count: int
    search_time_ms: int
    suggestions: List[str]


# 模拟的知识库管理服务
class KnowledgeManagementService:
    """知识库管理服务"""
    
    def __init__(self):
        self.categories = {}  # category_id -> category_data
        self.knowledge_items = {}  # knowledge_id -> knowledge_data
        self.feedbacks = {}  # feedback_id -> feedback_data
        self._init_default_data()
    
    def _init_default_data(self):
        """初始化默认数据"""
        # 创建默认分类
        default_categories = [
            {"id": "cat_diagnosis", "category_name": "诊断知识库", "description": "网络故障诊断相关知识"},
            {"id": "cat_execution", "category_name": "执行知识库", "description": "API接口文档和示例"},
            {"id": "cat_knowledge", "category_name": "知识管理库", "description": "运维最佳实践和经验"},
            {"id": "cat_analysis", "category_name": "分析知识库", "description": "数据分析和性能监控"},
            {"id": "cat_classification", "category_name": "问题分类知识库", "description": "问题类型分类和识别规则"}
        ]
        
        for cat in default_categories:
            cat.update({
                "parent_id": None,
                "color": "#2196F3",
                "icon": "folder",
                "sort_order": 0,
                "is_active": True,
                "created_at": datetime.now(),
                "updated_at": datetime.now()
            })
            self.categories[cat["id"]] = cat
        
        # 创建示例知识项
        sample_knowledge = {
            "id": "know_001",
            "title": "交换机端口故障诊断方法",
            "content": "# 交换机端口故障诊断\n\n## 常见症状\n- 端口链路指示灯异常\n- 设备无法通信\n\n## 诊断步骤\n1. 检查物理连接\n2. 查看端口状态\n3. 检查VLAN配置",
            "content_type": "markdown",
            "category_id": "cat_diagnosis",
            "tags": ["交换机", "端口", "故障诊断"],
            "keywords": "交换机 端口 故障 诊断 链路",
            "priority": 8,
            "confidence_score": 0.9,
            "quality_score": 0.85,
            "usage_count": 15,
            "positive_feedback_count": 12,
            "negative_feedback_count": 2,
            "average_rating": 4.2,
            "source": "manual",
            "author": "admin",
            "reviewer": "expert",
            "review_status": "approved",
            "is_active": True,
            "created_at": datetime.now(),
            "updated_at": datetime.now(),
            "last_used_at": datetime.now()
        }
        self.knowledge_items[sample_knowledge["id"]] = sample_knowledge
    
    async def create_category(self, category_data: KnowledgeCategoryRequest) -> str:
        """创建知识分类"""
        category_id = f"cat_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        category = {
            "id": category_id,
            "category_name": category_data.category_name,
            "parent_id": category_data.parent_id,
            "description": category_data.description,
            "color": category_data.color or "#2196F3",
            "icon": category_data.icon or "folder",
            "sort_order": category_data.sort_order,
            "is_active": True,
            "created_at": datetime.now(),
            "updated_at": datetime.now()
        }
        
        self.categories[category_id] = category
        logger.info(f"创建知识分类: {category_id}")
        return category_id
    
    async def create_knowledge_item(self, item_data: KnowledgeItemRequest) -> str:
        """创建知识项"""
        knowledge_id = f"know_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        knowledge = {
            "id": knowledge_id,
            "title": item_data.title,
            "content": item_data.content,
            "content_type": item_data.content_type.value,
            "category_id": item_data.category_id,
            "tags": item_data.tags,
            "keywords": item_data.keywords or "",
            "priority": item_data.priority,
            "confidence_score": 0.5,
            "quality_score": 0.5,
            "usage_count": 0,
            "positive_feedback_count": 0,
            "negative_feedback_count": 0,
            "average_rating": 3.0,
            "source": item_data.source,
            "author": item_data.author,
            "reviewer": None,
            "review_status": "pending",
            "is_active": True,
            "created_at": datetime.now(),
            "updated_at": datetime.now(),
            "last_used_at": None
        }
        
        self.knowledge_items[knowledge_id] = knowledge
        logger.info(f"创建知识项: {knowledge_id}")
        return knowledge_id
    
    async def search_knowledge(self, search_request: KnowledgeSearchRequest) -> Dict[str, Any]:
        """搜索知识"""
        query = search_request.query.lower()
        results = []
        
        for knowledge in self.knowledge_items.values():
            if not knowledge["is_active"]:
                continue
            
            # 简单的搜索匹配
            score = 0
            if query in knowledge["title"].lower():
                score += 10
            if query in knowledge["content"].lower():
                score += 5
            if any(query in tag.lower() for tag in knowledge["tags"]):
                score += 8
            if knowledge["keywords"] and query in knowledge["keywords"].lower():
                score += 6
            
            # 应用过滤条件
            if search_request.category_id and knowledge["category_id"] != search_request.category_id:
                continue
            if search_request.tags and not any(tag in knowledge["tags"] for tag in search_request.tags):
                continue
            if search_request.content_type and knowledge["content_type"] != search_request.content_type.value:
                continue
            if knowledge["quality_score"] < search_request.min_quality_score:
                continue
            
            if score > 0:
                results.append((knowledge, score))
        
        # 按分数排序
        results.sort(key=lambda x: x[1], reverse=True)
        results = results[:search_request.limit]
        
        return {
            "items": [item[0] for item in results],
            "total_count": len(results),
            "search_time_ms": 50,  # 模拟搜索时间
            "suggestions": ["交换机", "路由器", "VLAN"] if not results else []
        }
    
    async def submit_feedback(self, feedback_data: KnowledgeFeedbackRequest) -> str:
        """提交知识反馈"""
        feedback_id = f"feedback_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}"
        
        feedback = {
            "id": feedback_id,
            "knowledge_id": feedback_data.knowledge_id,
            "feedback_type": feedback_data.feedback_type,
            "rating": feedback_data.rating,
            "comment": feedback_data.comment,
            "user_id": feedback_data.user_id,
            "session_id": feedback_data.session_id,
            "created_at": datetime.now()
        }
        
        self.feedbacks[feedback_id] = feedback
        
        # 更新知识项的反馈统计
        if feedback_data.knowledge_id in self.knowledge_items:
            knowledge = self.knowledge_items[feedback_data.knowledge_id]
            if feedback_data.rating >= 4.0:
                knowledge["positive_feedback_count"] += 1
            elif feedback_data.rating <= 2.0:
                knowledge["negative_feedback_count"] += 1
            
            # 重新计算平均评分
            total_feedbacks = knowledge["positive_feedback_count"] + knowledge["negative_feedback_count"]
            if total_feedbacks > 0:
                knowledge["average_rating"] = (
                    knowledge["positive_feedback_count"] * 4.5 + knowledge["negative_feedback_count"] * 1.5
                ) / total_feedbacks
        
        logger.info(f"提交知识反馈: {feedback_id}")
        return feedback_id


# 全局服务实例
knowledge_service = KnowledgeManagementService()


# API端点定义
@router.post("/categories", response_model=Dict[str, str])
async def create_category(category_data: KnowledgeCategoryRequest):
    """创建知识分类"""
    try:
        category_id = await knowledge_service.create_category(category_data)
        return {
            "status": "success",
            "message": "知识分类创建成功",
            "category_id": category_id
        }
    except Exception as e:
        logger.error(f"创建知识分类失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/categories", response_model=List[KnowledgeCategoryResponse])
async def list_categories():
    """获取知识分类列表"""
    try:
        categories = []
        for cat in knowledge_service.categories.values():
            # 计算子分类和知识项数量
            children_count = len([c for c in knowledge_service.categories.values() if c["parent_id"] == cat["id"]])
            knowledge_count = len([k for k in knowledge_service.knowledge_items.values() if k["category_id"] == cat["id"]])
            
            categories.append(KnowledgeCategoryResponse(
                id=cat["id"],
                category_name=cat["category_name"],
                parent_id=cat["parent_id"],
                description=cat["description"],
                color=cat["color"],
                icon=cat["icon"],
                sort_order=cat["sort_order"],
                is_active=cat["is_active"],
                children_count=children_count,
                knowledge_count=knowledge_count,
                created_at=cat["created_at"],
                updated_at=cat["updated_at"]
            ))
        
        return sorted(categories, key=lambda x: x.sort_order)
    except Exception as e:
        logger.error(f"获取知识分类列表失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/items", response_model=Dict[str, str])
async def create_knowledge_item(item_data: KnowledgeItemRequest):
    """创建知识项"""
    try:
        knowledge_id = await knowledge_service.create_knowledge_item(item_data)
        return {
            "status": "success",
            "message": "知识项创建成功",
            "knowledge_id": knowledge_id
        }
    except Exception as e:
        logger.error(f"创建知识项失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/items/{knowledge_id}", response_model=KnowledgeItemResponse)
async def get_knowledge_item(knowledge_id: str = Path(..., description="知识项ID")):
    """获取指定知识项"""
    knowledge = knowledge_service.knowledge_items.get(knowledge_id)
    if not knowledge:
        raise HTTPException(status_code=404, detail="知识项不存在")
    
    # 获取分类名称
    category_name = None
    if knowledge["category_id"] and knowledge["category_id"] in knowledge_service.categories:
        category_name = knowledge_service.categories[knowledge["category_id"]]["category_name"]
    
    return KnowledgeItemResponse(
        id=knowledge["id"],
        title=knowledge["title"],
        content=knowledge["content"],
        content_type=ContentType(knowledge["content_type"]),
        category_id=knowledge["category_id"],
        category_name=category_name,
        tags=knowledge["tags"],
        keywords=knowledge["keywords"],
        priority=knowledge["priority"],
        confidence_score=knowledge["confidence_score"],
        quality_score=knowledge["quality_score"],
        usage_count=knowledge["usage_count"],
        positive_feedback_count=knowledge["positive_feedback_count"],
        negative_feedback_count=knowledge["negative_feedback_count"],
        average_rating=knowledge["average_rating"],
        source=knowledge["source"],
        author=knowledge["author"],
        reviewer=knowledge["reviewer"],
        review_status=ReviewStatus(knowledge["review_status"]),
        is_active=knowledge["is_active"],
        created_at=knowledge["created_at"],
        updated_at=knowledge["updated_at"],
        last_used_at=knowledge["last_used_at"]
    )


@router.post("/search", response_model=KnowledgeSearchResponse)
async def search_knowledge(search_request: KnowledgeSearchRequest):
    """搜索知识"""
    try:
        result = await knowledge_service.search_knowledge(search_request)
        
        # 转换为响应格式
        items = []
        for knowledge in result["items"]:
            category_name = None
            if knowledge["category_id"] and knowledge["category_id"] in knowledge_service.categories:
                category_name = knowledge_service.categories[knowledge["category_id"]]["category_name"]
            
            items.append(KnowledgeItemResponse(
                id=knowledge["id"],
                title=knowledge["title"],
                content=knowledge["content"][:200] + "..." if len(knowledge["content"]) > 200 else knowledge["content"],
                content_type=ContentType(knowledge["content_type"]),
                category_id=knowledge["category_id"],
                category_name=category_name,
                tags=knowledge["tags"],
                keywords=knowledge["keywords"],
                priority=knowledge["priority"],
                confidence_score=knowledge["confidence_score"],
                quality_score=knowledge["quality_score"],
                usage_count=knowledge["usage_count"],
                positive_feedback_count=knowledge["positive_feedback_count"],
                negative_feedback_count=knowledge["negative_feedback_count"],
                average_rating=knowledge["average_rating"],
                source=knowledge["source"],
                author=knowledge["author"],
                reviewer=knowledge["reviewer"],
                review_status=ReviewStatus(knowledge["review_status"]),
                is_active=knowledge["is_active"],
                created_at=knowledge["created_at"],
                updated_at=knowledge["updated_at"],
                last_used_at=knowledge["last_used_at"]
            ))
        
        return KnowledgeSearchResponse(
            items=items,
            total_count=result["total_count"],
            search_time_ms=result["search_time_ms"],
            suggestions=result["suggestions"]
        )
    except Exception as e:
        logger.error(f"搜索知识失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/feedback", response_model=Dict[str, str])
async def submit_knowledge_feedback(feedback_data: KnowledgeFeedbackRequest):
    """提交知识反馈"""
    try:
        # 验证知识项存在
        if feedback_data.knowledge_id not in knowledge_service.knowledge_items:
            raise HTTPException(status_code=404, detail="知识项不存在")
        
        feedback_id = await knowledge_service.submit_feedback(feedback_data)
        return {
            "status": "success",
            "message": "反馈提交成功",
            "feedback_id": feedback_id
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"提交知识反馈失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats", response_model=Dict[str, Any])
async def get_knowledge_statistics():
    """获取知识库统计信息"""
    try:
        total_categories = len(knowledge_service.categories)
        total_knowledge = len(knowledge_service.knowledge_items)
        total_feedbacks = len(knowledge_service.feedbacks)
        
        active_knowledge = len([k for k in knowledge_service.knowledge_items.values() if k["is_active"]])
        pending_review = len([k for k in knowledge_service.knowledge_items.values() if k["review_status"] == "pending"])
        
        # 按分类统计
        category_stats = {}
        for cat_id, cat in knowledge_service.categories.items():
            knowledge_count = len([k for k in knowledge_service.knowledge_items.values() if k["category_id"] == cat_id])
            category_stats[cat["category_name"]] = knowledge_count
        
        return {
            "total_categories": total_categories,
            "total_knowledge": total_knowledge,
            "active_knowledge": active_knowledge,
            "pending_review": pending_review,
            "total_feedbacks": total_feedbacks,
            "category_distribution": category_stats,
            "last_updated": datetime.now()
        }
    except Exception as e:
        logger.error(f"获取知识库统计失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# 导出路由器
__all__ = ["router", "knowledge_service"]