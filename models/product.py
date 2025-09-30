# ==================================================
# 产品数据模型
# ==================================================

"""
产品相关的数据模型定义
包含产品的完整信息模型
使用 msgspec.Struct 以获得更好的性能（LiteStar v2+ 推荐）
"""

from typing import Optional
from msgspec import Struct


# ==================================================
# 产品数据模型
# ==================================================

class Product(Struct):
    """
    产品数据模型
    包含产品的所有基础信息和扩展信息
    """
    # 必需字段（无默认值）
    id: int
    name: str
    price: float
    category: str
    brand: str
    stock: int
    # 可选字段（有默认值）
    description: Optional[str] = None
    weight: Optional[float] = None
    dimensions: Optional[str] = None
    color: Optional[str] = None
    material: Optional[str] = None
    origin: Optional[str] = None
    warranty: Optional[str] = None
