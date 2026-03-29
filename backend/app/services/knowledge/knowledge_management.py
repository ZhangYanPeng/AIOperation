"""
知识库分类体系和管理服务
支持故障诊断、接口文档、最佳实践、案例研究等分类
"""
from typing import Dict, List, Any, Optional
from enum import Enum
import json
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from app.core.logging import get_logger

logger = get_logger(__name__)


class KnowledgeCategory(str, Enum):
    """知识库主分类"""
    TROUBLESHOOTING = "troubleshooting"  # 故障诊断
    INTERFACES = "interfaces"            # 接口文档
    BEST_PRACTICES = "best_practices"    # 最佳实践
    CASE_STUDIES = "case_studies"        # 案例研究


class KnowledgeStatus(str, Enum):
    """知识状态"""
    DRAFT = "draft"           # 草稿
    ACTIVE = "active"         # 活跃
    ARCHIVED = "archived"     # 已归档
    DEPRECATED = "deprecated" # 已废弃


@dataclass
class KnowledgeItem:
    """知识条目"""
    id: str
    title: str
    content: str
    category: KnowledgeCategory
    subcategory: str
    tags: List[str] = field(default_factory=list)
    author: str = ""
    version: str = "1.0"
    status: KnowledgeStatus = KnowledgeStatus.ACTIVE
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)
    quality_score: float = 0.0
    usage_count: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "id": self.id,
            "title": self.title,
            "content": self.content,
            "category": self.category,
            "subcategory": self.subcategory,
            "tags": self.tags,
            "author": self.author,
            "version": self.version,
            "status": self.status,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "metadata": self.metadata,
            "quality_score": self.quality_score,
            "usage_count": self.usage_count
        }


@dataclass
class CategoryDefinition:
    """分类定义"""
    id: str
    name: str
    description: str
    parent_id: Optional[str] = None
    children: List[str] = field(default_factory=list)
    extensible: bool = True
    max_depth: int = 10
    custom_fields: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "parent_id": self.parent_id,
            "children": self.children,
            "extensible": self.extensible,
            "max_depth": self.max_depth,
            "custom_fields": self.custom_fields
        }


class KnowledgeClassificationSystem:
    """知识库分类体系"""
    
    def __init__(self):
        self.categories = {}
        self.category_tree = {}
        self._init_default_categories()
    
    def _init_default_categories(self):
        """初始化默认分类体系"""
        # 故障诊断分类
        troubleshooting_categories = {
            "network_faults": CategoryDefinition(
                id="network_faults",
                name="网络故障",
                description="网络相关的故障和问题",
                children=["physical_connection", "network_topology", "protocol_layer"]
            ),
            "physical_connection": CategoryDefinition(
                id="physical_connection",
                name="物理连接故障",
                description="网线连接、端口故障、设备电源问题",
                parent_id="network_faults",
                children=["cable_issues", "port_faults", "power_issues"]
            ),
            "cable_issues": CategoryDefinition(
                id="cable_issues",
                name="网线连接问题",
                description="网线连接相关问题",
                parent_id="physical_connection"
            ),
            "port_faults": CategoryDefinition(
                id="port_faults",
                name="端口故障",
                description="交换机和设备端口故障",
                parent_id="physical_connection"
            ),
            "power_issues": CategoryDefinition(
                id="power_issues",
                name="设备电源问题",
                description="设备供电相关问题",
                parent_id="physical_connection"
            ),
            "network_topology": CategoryDefinition(
                id="network_topology",
                name="网络拓扑故障",
                description="路由配置、VLAN配置、子网划分等问题",
                parent_id="network_faults",
                children=["routing_issues", "vlan_issues", "subnet_issues"]
            ),
            "protocol_layer": CategoryDefinition(
                id="protocol_layer",
                name="协议层故障",
                description="IP地址冲突、DNS解析、DHCP分配等问题",
                parent_id="network_faults",
                children=["ip_conflicts", "dns_issues", "dhcp_issues"]
            ),
            "device_faults": CategoryDefinition(
                id="device_faults",
                name="设备故障",
                description="交换机、路由器、服务器等设备故障",
                children=["network_devices", "security_devices", "compute_devices"]
            ),
            "policy_faults": CategoryDefinition(
                id="policy_faults",
                name="策略故障",
                description="网络策略、安全策略、认证策略故障",
                children=["network_policy", "security_policy", "auth_policy"]
            ),
            "application_faults": CategoryDefinition(
                id="application_faults",
                name="应用故障",
                description="业务服务、数据库、中间件故障",
                children=["business_services", "database_issues", "middleware_issues"]
            )
        }
        
        # 接口文档分类
        interface_categories = {
            "network_management": CategoryDefinition(
                id="network_management",
                name="网络管理接口",
                description="网络设备管理相关接口",
                children=["device_control", "monitoring", "configuration"]
            ),
            "monitoring_apis": CategoryDefinition(
                id="monitoring_apis",
                name="监控接口",
                description="系统监控和告警接口",
                children=["health_check", "metrics", "alerts"]
            ),
            "automation_apis": CategoryDefinition(
                id="automation_apis",
                name="自动化接口",
                description="自动化运维接口",
                children=["deployment", "maintenance", "backup"]
            )
        }
        
        # 最佳实践分类
        best_practice_categories = {
            "operational_procedures": CategoryDefinition(
                id="operational_procedures",
                name="运维操作规范",
                description="标准化运维操作流程",
                children=["maintenance", "troubleshooting", "monitoring"]
            ),
            "security_guidelines": CategoryDefinition(
                id="security_guidelines",
                name="安全配置指南",
                description="安全相关的配置和操作指南",
                children=["access_control", "encryption", "audit"]
            ),
            "performance_optimization": CategoryDefinition(
                id="performance_optimization",
                name="性能优化建议",
                description="系统和网络性能优化方法",
                children=["network_tuning", "system_tuning", "application_tuning"]
            )
        }
        
        # 案例研究分类
        case_study_categories = {
            "success_cases": CategoryDefinition(
                id="success_cases",
                name="成功案例",
                description="成功解决的故障案例",
                children=["network_cases", "system_cases", "application_cases"]
            ),
            "lessons_learned": CategoryDefinition(
                id="lessons_learned",
                name="经验教训",
                description="从故障中总结的经验教训",
                children=["failure_analysis", "prevention_measures", "improvement_suggestions"]
            )
        }
        
        # 合并所有分类
        all_categories = {
            **troubleshooting_categories,
            **interface_categories,
            **best_practice_categories,
            **case_study_categories
        }
        
        for category_id, category in all_categories.items():
            self.categories[category_id] = category
        
        # 构建分类树
        self._build_category_tree()
    
    def _build_category_tree(self):
        """构建分类树结构"""
        # 找出根分类
        root_categories = [cat for cat in self.categories.values() if cat.parent_id is None]
        
        def build_subtree(category: CategoryDefinition) -> Dict[str, Any]:
            subtree = {
                "id": category.id,
                "name": category.name,
                "description": category.description,
                "children": {}
            }
            
            for child_id in category.children:
                if child_id in self.categories:
                    child_category = self.categories[child_id]
                    subtree["children"][child_id] = build_subtree(child_category)
            
            return subtree
        
        for root_cat in root_categories:
            self.category_tree[root_cat.id] = build_subtree(root_cat)
    
    def create_category(
        self,
        name: str,
        description: str,
        parent_id: Optional[str] = None,
        custom_fields: Optional[Dict[str, Any]] = None
    ) -> str:
        """创建新分类"""
        category_id = str(uuid.uuid4())
        
        # 验证父分类存在且允许扩展
        if parent_id:
            if parent_id not in self.categories:
                raise ValueError(f"Parent category {parent_id} not found")
            
            parent_category = self.categories[parent_id]
            if not parent_category.extensible:
                raise ValueError(f"Parent category {parent_id} is not extensible")
            
            # 检查深度限制
            depth = self._calculate_category_depth(parent_id)
            if depth >= parent_category.max_depth:
                raise ValueError(f"Maximum depth {parent_category.max_depth} exceeded")
        
        # 创建新分类
        new_category = CategoryDefinition(
            id=category_id,
            name=name,
            description=description,
            parent_id=parent_id,
            custom_fields=custom_fields or {}
        )
        
        self.categories[category_id] = new_category
        
        # 更新父分类的子分类列表
        if parent_id:
            self.categories[parent_id].children.append(category_id)
        
        # 重建分类树
        self._build_category_tree()
        
        logger.info("Category created", category_id=category_id, name=name, parent_id=parent_id)
        
        return category_id
    
    def update_category(self, category_id: str, updates: Dict[str, Any]) -> bool:
        """更新分类信息"""
        if category_id not in self.categories:
            return False
        
        category = self.categories[category_id]
        
        if "name" in updates:
            category.name = updates["name"]
        if "description" in updates:
            category.description = updates["description"]
        if "custom_fields" in updates:
            category.custom_fields.update(updates["custom_fields"])
        
        # 重建分类树
        self._build_category_tree()
        
        logger.info("Category updated", category_id=category_id, updates=updates)
        
        return True
    
    def delete_category(self, category_id: str, force: bool = False) -> bool:
        """删除分类"""
        if category_id not in self.categories:
            return False
        
        category = self.categories[category_id]
        
        # 检查是否有子分类
        if category.children and not force:
            raise ValueError(f"Category {category_id} has children, use force=True to delete")
        
        # 递归删除子分类
        if force:
            for child_id in category.children.copy():
                self.delete_category(child_id, force=True)
        
        # 从父分类中移除
        if category.parent_id:
            parent = self.categories[category.parent_id]
            if category_id in parent.children:
                parent.children.remove(category_id)
        
        # 删除分类
        del self.categories[category_id]
        
        # 重建分类树
        self._build_category_tree()
        
        logger.info("Category deleted", category_id=category_id, force=force)
        
        return True
    
    def get_category_tree(self, root_id: Optional[str] = None, max_depth: Optional[int] = None) -> Dict[str, Any]:
        """获取分类树"""
        if root_id:
            if root_id in self.category_tree:
                tree = {root_id: self.category_tree[root_id]}
            elif root_id in self.categories:
                # 如果是子分类，构建子树
                category = self.categories[root_id]
                tree = {root_id: self._build_subtree_from_category(category)}
            else:
                return {}
        else:
            tree = self.category_tree.copy()
        
        # 应用深度限制
        if max_depth is not None:
            tree = self._limit_tree_depth(tree, max_depth)
        
        return tree
    
    def get_category_path(self, category_id: str) -> List[str]:
        """获取分类路径"""
        if category_id not in self.categories:
            return []
        
        path = []
        current_id = category_id
        
        while current_id:
            category = self.categories[current_id]
            path.insert(0, current_id)
            current_id = category.parent_id
        
        return path
    
    def validate_category_structure(self) -> Dict[str, Any]:
        """验证分类结构"""
        validation_result = {
            "valid": True,
            "errors": [],
            "warnings": []
        }
        
        # 检查循环引用
        for category_id, category in self.categories.items():
            if self._has_circular_reference(category_id):
                validation_result["valid"] = False
                validation_result["errors"].append(f"Circular reference detected in category {category_id}")
        
        # 检查孤儿分类
        for category_id, category in self.categories.items():
            if category.parent_id and category.parent_id not in self.categories:
                validation_result["warnings"].append(f"Category {category_id} has missing parent {category.parent_id}")
        
        return validation_result
    
    def export_categories(self, format: str = "json") -> str:
        """导出分类配置"""
        if format == "json":
            export_data = {
                "categories": {cid: cat.to_dict() for cid, cat in self.categories.items()},
                "tree": self.category_tree
            }
            return json.dumps(export_data, indent=2, ensure_ascii=False)
        else:
            raise ValueError(f"Unsupported export format: {format}")
    
    def import_categories(self, config_data: str, merge_mode: str = "replace") -> Dict[str, Any]:
        """导入分类配置"""
        try:
            data = json.loads(config_data)
            
            if merge_mode == "replace":
                # 清空现有分类
                self.categories.clear()
                self.category_tree.clear()
            
            # 导入分类
            imported_count = 0
            for category_data in data.get("categories", {}).values():
                category = CategoryDefinition(
                    id=category_data["id"],
                    name=category_data["name"],
                    description=category_data["description"],
                    parent_id=category_data.get("parent_id"),
                    children=category_data.get("children", []),
                    extensible=category_data.get("extensible", True),
                    max_depth=category_data.get("max_depth", 10),
                    custom_fields=category_data.get("custom_fields", {})
                )
                self.categories[category.id] = category
                imported_count += 1
            
            # 重建分类树
            self._build_category_tree()
            
            return {
                "success": True,
                "imported_count": imported_count,
                "total_categories": len(self.categories)
            }
            
        except Exception as e:
            logger.error("Failed to import categories", error=str(e))
            return {
                "success": False,
                "error": str(e)
            }
    
    def _calculate_category_depth(self, category_id: str) -> int:
        """计算分类深度"""
        depth = 0
        current_id = category_id
        
        while current_id and current_id in self.categories:
            current_id = self.categories[current_id].parent_id
            depth += 1
            
            # 防止无限循环
            if depth > 100:
                break
        
        return depth
    
    def _has_circular_reference(self, category_id: str, visited: Optional[set] = None) -> bool:
        """检查是否存在循环引用"""
        if visited is None:
            visited = set()
        
        if category_id in visited:
            return True
        
        visited.add(category_id)
        
        if category_id in self.categories:
            category = self.categories[category_id]
            for child_id in category.children:
                if self._has_circular_reference(child_id, visited.copy()):
                    return True
        
        return False
    
    def _build_subtree_from_category(self, category: CategoryDefinition) -> Dict[str, Any]:
        """从分类构建子树"""
        subtree = {
            "id": category.id,
            "name": category.name,
            "description": category.description,
            "children": {}
        }
        
        for child_id in category.children:
            if child_id in self.categories:
                child_category = self.categories[child_id]
                subtree["children"][child_id] = self._build_subtree_from_category(child_category)
        
        return subtree
    
    def _limit_tree_depth(self, tree: Dict[str, Any], max_depth: int, current_depth: int = 0) -> Dict[str, Any]:
        """限制树的深度"""
        if current_depth >= max_depth:
            return {}
        
        limited_tree = {}
        for key, value in tree.items():
            if isinstance(value, dict) and "children" in value:
                limited_value = value.copy()
                limited_value["children"] = self._limit_tree_depth(
                    value["children"], 
                    max_depth, 
                    current_depth + 1
                )
                limited_tree[key] = limited_value
            else:
                limited_tree[key] = value
        
        return limited_tree


class KnowledgeManagementService:
    """知识库管理服务"""
    
    def __init__(self):
        self.classification_system = KnowledgeClassificationSystem()
        self.knowledge_items = {}
        self.indexes = {
            "by_category": {},
            "by_tag": {},
            "by_author": {}
        }
    
    def create_knowledge_item(
        self,
        title: str,
        content: str,
        category: str,
        subcategory: str,
        author: str = "",
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """创建知识条目"""
        item_id = str(uuid.uuid4())
        
        # 验证分类存在
        if category not in self.classification_system.categories:
            raise ValueError(f"Category {category} not found")
        
        knowledge_item = KnowledgeItem(
            id=item_id,
            title=title,
            content=content,
            category=KnowledgeCategory(category) if isinstance(category, str) else category,
            subcategory=subcategory,
            author=author,
            tags=tags or [],
            metadata=metadata or {}
        )
        
        self.knowledge_items[item_id] = knowledge_item
        self._update_indexes(knowledge_item)
        
        logger.info("Knowledge item created", item_id=item_id, title=title, category=category)
        
        return item_id
    
    def update_knowledge_item(self, item_id: str, updates: Dict[str, Any]) -> bool:
        """更新知识条目"""
        if item_id not in self.knowledge_items:
            return False
        
        item = self.knowledge_items[item_id]
        
        # 更新字段
        for field, value in updates.items():
            if hasattr(item, field):
                setattr(item, field, value)
        
        item.updated_at = datetime.now()
        item.version = str(float(item.version) + 0.1)
        
        # 更新索引
        self._update_indexes(item)
        
        logger.info("Knowledge item updated", item_id=item_id, updates=list(updates.keys()))
        
        return True
    
    def get_knowledge_item(self, item_id: str) -> Optional[KnowledgeItem]:
        """获取知识条目"""
        return self.knowledge_items.get(item_id)
    
    def search_knowledge(
        self,
        query: Optional[str] = None,
        category: Optional[str] = None,
        tags: Optional[List[str]] = None,
        author: Optional[str] = None,
        status: Optional[KnowledgeStatus] = None
    ) -> List[KnowledgeItem]:
        """搜索知识条目"""
        results = list(self.knowledge_items.values())
        
        # 按分类过滤
        if category:
            results = [item for item in results if item.category == category or item.subcategory == category]
        
        # 按标签过滤
        if tags:
            results = [item for item in results if any(tag in item.tags for tag in tags)]
        
        # 按作者过滤
        if author:
            results = [item for item in results if item.author == author]
        
        # 按状态过滤
        if status:
            results = [item for item in results if item.status == status]
        
        # 按查询词过滤
        if query:
            query_lower = query.lower()
            results = [
                item for item in results 
                if query_lower in item.title.lower() or query_lower in item.content.lower()
            ]
        
        # 按质量分数和使用次数排序
        results.sort(key=lambda x: (x.quality_score, x.usage_count), reverse=True)
        
        return results
    
    def _update_indexes(self, item: KnowledgeItem):
        """更新索引"""
        # 分类索引
        if item.category not in self.indexes["by_category"]:
            self.indexes["by_category"][item.category] = []
        if item.id not in self.indexes["by_category"][item.category]:
            self.indexes["by_category"][item.category].append(item.id)
        
        # 标签索引
        for tag in item.tags:
            if tag not in self.indexes["by_tag"]:
                self.indexes["by_tag"][tag] = []
            if item.id not in self.indexes["by_tag"][tag]:
                self.indexes["by_tag"][tag].append(item.id)
        
        # 作者索引
        if item.author:
            if item.author not in self.indexes["by_author"]:
                self.indexes["by_author"][item.author] = []
            if item.id not in self.indexes["by_author"][item.author]:
                self.indexes["by_author"][item.author].append(item.id)


# 全局知识管理服务实例
_knowledge_service: Optional[KnowledgeManagementService] = None


def get_knowledge_management_service() -> KnowledgeManagementService:
    """获取知识管理服务实例"""
    global _knowledge_service
    if _knowledge_service is None:
        _knowledge_service = KnowledgeManagementService()
    return _knowledge_service