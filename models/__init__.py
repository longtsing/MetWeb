# ==================================================
# 数据模型包初始化文件
# ==================================================

"""
数据模型包，包含所有业务相关的数据模型
每个模型类都在单独的文件中定义，便于维护和管理
"""

from .user import User, UserCreate, UserUpdate
from .product import Product

# 导出所有模型类
__all__ = [
    "User",
    "UserCreate", 
    "UserUpdate",
    "Product"
]
