"""
简化的向量服务
"""
from typing import Optional


class VectorService:
    """简化的向量服务"""
    
    def __init__(self):
        pass


# 全局VectorService实例
_vector_service: Optional[VectorService] = None


def get_vector_service() -> VectorService:
    """获取向量服务实例"""
    global _vector_service
    if _vector_service is None:
        _vector_service = VectorService()
    return _vector_service