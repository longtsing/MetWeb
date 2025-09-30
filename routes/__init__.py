# ==================================================
# Routes 包初始化文件
# ==================================================

"""
routes 包用于存放所有业务相关的端点
包含用户管理、产品管理、健康检查等业务逻辑
"""

from .users import user_routes
from .products import product_routes  
from .health import health_routes

# 导出所有路由处理器
__all__ = [
    "user_routes",
    "product_routes", 
    "health_routes"
]
