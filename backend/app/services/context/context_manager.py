"""
上下文管理器
负责诊断过程中的上下文信息管理、业务信息提取和跨步骤传递
"""
from typing import Dict, List, Any, Optional
from datetime import datetime
from app.core.logging import get_logger

logger = get_logger(__name__)


class DiagnosisContext:
    """诊断上下文数据模型"""
    
    def __init__(self, session_id: str, problem_description: str):
        self.session_id = session_id
        self.problem_description = problem_description
        self.current_step = None
        self.step_history = []
        self.extracted_info = {}
        self.api_results = []
        self.next_step_params = {}
        self.created_at = datetime.now()
        self.updated_at = datetime.now()
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "session_id": self.session_id,
            "problem_description": self.problem_description,
            "current_step": self.current_step,
            "step_history": self.step_history,
            "extracted_info": self.extracted_info,
            "api_results": self.api_results,
            "next_step_params": self.next_step_params,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'DiagnosisContext':
        """从字典创建"""
        context = cls(
            session_id=data.get("session_id", ""),
            problem_description=data.get("problem_description", "")
        )
        context.current_step = data.get("current_step")
        context.step_history = data.get("step_history", [])
        context.extracted_info = data.get("extracted_info", {})
        context.api_results = data.get("api_results", [])
        context.next_step_params = data.get("next_step_params", {})
        return context


class ContextManager:
    """上下文管理器"""
    
    def __init__(self):
        self.contexts: Dict[str, DiagnosisContext] = {}
    
    def create_context(
        self,
        session_id: str,
        problem_description: str
    ) -> DiagnosisContext:
        """创建新的诊断上下文"""
        logger.info(
            "📝 [上下文管理器] 创建新诊断上下文",
            session_id=session_id
        )
        
        context = DiagnosisContext(session_id, problem_description)
        self.contexts[session_id] = context
        return context
    
    def get_context(self, session_id: str) -> Optional[DiagnosisContext]:
        """获取诊断上下文"""
        return self.contexts.get(session_id)
    
    def update_current_step(
        self,
        session_id: str,
        step_info: Dict[str, Any]
    ) -> bool:
        """更新当前步骤"""
        context = self.get_context(session_id)
        if not context:
            logger.error("上下文不存在", session_id=session_id)
            return False
        
        context.current_step = step_info
        context.updated_at = datetime.now()
        
        logger.info(
            "✅ [上下文管理器] 更新当前步骤",
            session_id=session_id,
            step=step_info.get("description", "")[:50]
        )
        return True
    
    def add_step_to_history(
        self,
        session_id: str,
        step_info: Dict[str, Any],
        result: Dict[str, Any]
    ) -> bool:
        """添加步骤到历史记录"""
        context = self.get_context(session_id)
        if not context:
            logger.error("上下文不存在", session_id=session_id)
            return False
        
        history_entry = {
            "step": step_info,
            "result": result,
            "timestamp": datetime.now().isoformat()
        }
        
        context.step_history.append(history_entry)
        context.updated_at = datetime.now()
        
        logger.info(
            "📋 [上下文管理器] 添加步骤到历史",
            session_id=session_id,
            total_steps=len(context.step_history)
        )
        return True
    
    def extract_and_store_info(
        self,
        session_id: str,
        api_result: Dict[str, Any],
        return_mapping: Dict[str, Any]
    ) -> Dict[str, Any]:
        """从API结果中提取业务信息并存储到上下文"""
        context = self.get_context(session_id)
        if not context:
            logger.error("上下文不存在", session_id=session_id)
            return {}
        
        extracted = {}
        
        try:
            for key, mapping_config in return_mapping.items():
                technical_path = mapping_config.get("technical_path", "")
                context_key = mapping_config.get("context_key", key)
                business_concept = mapping_config.get("business_concept", key)
                
                # 按路径提取值
                value = self._extract_by_path(api_result, technical_path)
                if value is not None:
                    extracted[context_key] = value
                    context.extracted_info[context_key] = value
                    
                    logger.info(
                        "🔍 [上下文管理器] 提取业务信息",
                        session_id=session_id,
                        business_concept=business_concept,
                        context_key=context_key,
                        value=str(value)[:50]
                    )
            
            context.updated_at = datetime.now()
            
        except Exception as e:
            logger.error("提取业务信息失败", session_id=session_id, error=str(e))
        
        return extracted
    
    def _extract_by_path(self, data: Dict[str, Any], path: str) -> Any:
        """按路径提取数据"""
        if not path or not data:
            return None
        
        parts = path.split(".")
        current = data
        
        for part in parts:
            # 处理数组索引
            if "[" in part and "]" in part:
                key = part[:part.index("[")]
                index = int(part[part.index("[")+1:part.index("]")])
                if isinstance(current, dict) and key in current:
                    current = current[key]
                    if isinstance(current, list) and len(current) > index:
                        current = current[index]
                    else:
                        return None
                else:
                    return None
            else:
                if isinstance(current, dict) and part in current:
                    current = current[part]
                else:
                    return None
        
        return current
    
    def store_api_result(
        self,
        session_id: str,
        api_identifier: str,
        result: Dict[str, Any]
    ) -> bool:
        """存储API调用结果"""
        context = self.get_context(session_id)
        if not context:
            logger.error("上下文不存在", session_id=session_id)
            return False
        
        api_result_entry = {
            "api": api_identifier,
            "result": result,
            "timestamp": datetime.now().isoformat()
        }
        
        context.api_results.append(api_result_entry)
        context.updated_at = datetime.now()
        
        logger.info(
            "💾 [上下文管理器] 存储API结果",
            session_id=session_id,
            api=api_identifier,
            total_results=len(context.api_results)
        )
        return True
    
    def prepare_next_step_params(
        self,
        session_id: str,
        param_mapping: Dict[str, Any]
    ) -> Dict[str, Any]:
        """根据参数映射准备下一步的参数"""
        context = self.get_context(session_id)
        if not context:
            logger.error("上下文不存在", session_id=session_id)
            return {}
        
        params = {}
        
        for param_name, mapping_config in param_mapping.items():
            rule_type = mapping_config.get("rule_type")
            
            if rule_type == "context_ref":
                # 从上下文中引用
                context_path = mapping_config.get("context_path", "")
                value = self._extract_from_context_path(context, context_path)
                if value is not None:
                    params[param_name] = value
            
            elif rule_type == "default":
                # 使用默认值
                params[param_name] = mapping_config.get("default_value")
        
        context.next_step_params = params
        context.updated_at = datetime.now()
        
        logger.info(
            "🔧 [上下文管理器] 准备下一步参数",
            session_id=session_id,
            param_count=len(params)
        )
        
        return params
    
    def _extract_from_context_path(
        self,
        context: DiagnosisContext,
        path: str
    ) -> Any:
        """从上下文路径提取值"""
        if not path:
            return None
        
        # 支持的路径格式：extracted_info.key, api_results[-1].result.data
        parts = path.split(".")
        
        if parts[0] == "extracted_info":
            current = context.extracted_info
            for part in parts[1:]:
                if isinstance(current, dict) and part in current:
                    current = current[part]
                else:
                    return None
            return current
        
        elif parts[0] == "api_results":
            # 支持 api_results[-1] 格式
            if len(parts) > 1 and "[" in parts[1]:
                index_str = parts[1][parts[1].index("[")+1:parts[1].index("]")]
                index = int(index_str)
                if len(context.api_results) > abs(index):
                    current = context.api_results[index]
                    for part in parts[2:]:
                        if isinstance(current, dict) and part in current:
                            current = current[part]
                        else:
                            return None
                    return current
        
        return None
    
    def get_context_summary(self, session_id: str) -> Dict[str, Any]:
        """获取上下文摘要（用于压缩上下文）"""
        context = self.get_context(session_id)
        if not context:
            return {}
        
        # 保留核心字段
        summary = {
            "session_id": context.session_id,
            "problem_description": context.problem_description,
            "current_step": context.current_step,
            "extracted_info": context.extracted_info,
            "next_step_params": context.next_step_params,
            # 只保留最近3步的历史
            "recent_steps": context.step_history[-3:] if len(context.step_history) > 3 else context.step_history,
            "total_steps": len(context.step_history)
        }
        
        return summary
    
    def clear_context(self, session_id: str) -> bool:
        """清除上下文"""
        if session_id in self.contexts:
            del self.contexts[session_id]
            logger.info("🗑️ [上下文管理器] 清除上下文", session_id=session_id)
            return True
        return False


# 全局上下文管理器实例
_context_manager = None


def get_context_manager() -> ContextManager:
    """获取全局上下文管理器实例"""
    global _context_manager
    if _context_manager is None:
        _context_manager = ContextManager()
    return _context_manager
