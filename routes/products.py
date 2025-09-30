# ==================================================
# 产品管理相关端点 - 使用 Router 分层
# ==================================================

"""
产品管理相关的所有端点
使用 LiteStar Router 实现路由分层和组织
"""

from typing import List, Optional
from datetime import datetime
import random
from litestar import Router, get
from litestar.exceptions import HTTPException

from models import Product


# ==================================================
# 测试数据生成函数
# ==================================================

def generate_large_product_data(count: int = 1000) -> List[Product]:
    """
    生成大量产品测试数据
    
    Args:
        count: 要生成的产品数量，默认1000条
    
    Returns:
        产品列表
    """
    # 预定义的产品分类列表
    categories = ["电子产品", "服装", "食品", "图书", "家居", "运动", "美妆", "汽车", "母婴", "宠物"]
    # 预定义的品牌列表
    brands = ["苹果", "华为", "小米", "三星", "联想", "戴尔", "索尼", "松下", "佳能", "尼康"]
    # 预定义的颜色列表
    colors = ["黑色", "白色", "银色", "金色", "蓝色", "红色", "绿色", "紫色"]
    # 预定义的材质列表
    materials = ["塑料", "金属", "玻璃", "陶瓷", "布料", "皮革", "木材", "橡胶"]
    # 预定义的产地列表
    origins = ["中国", "美国", "日本", "德国", "韩国", "法国", "意大利", "英国"]
    
    products = []  # 产品列表
    
    # 循环生成指定数量的产品
    for i in range(1, count + 1):
        # 创建产品对象
        product = Product(
            id=i,  # 产品ID
            name=f"产品 {i} - {random.choice(categories)}专用",  # 产品名称
            price=round(random.uniform(10.0, 9999.99), 2),  # 随机价格
            category=random.choice(categories),  # 随机选择分类
            brand=random.choice(brands),  # 随机选择品牌
            stock=random.randint(0, 1000),  # 随机库存数量
            description=f"这是产品 {i} 的详细描述，具有优良的品质和性能。适合各种场合使用，性价比极高。",  # 产品描述
            weight=round(random.uniform(0.1, 50.0), 2) if random.choice([True, False]) else None,  # 50% 概率有重量
            dimensions=f"{random.randint(10, 100)}x{random.randint(10, 100)}x{random.randint(5, 50)}cm" if random.choice([True, False]) else None,  # 50% 概率有尺寸
            color=random.choice(colors) if random.choice([True, False]) else None,  # 50% 概率有颜色
            material=random.choice(materials) if random.choice([True, False]) else None,  # 50% 概率有材质
            origin=random.choice(origins) if random.choice([True, False]) else None,  # 50% 概率有产地
            warranty=f"{random.randint(1, 36)}个月保修" if random.choice([True, False]) else None  # 50% 概率有保修信息
        )
        products.append(product)  # 添加到产品列表
    
    return products


# ==================================================
# 内存数据存储（演示用途）
# ==================================================

# 生成大量测试数据（10万条产品数据）
products_db = generate_large_product_data(100000)


# ==================================================
# 产品管理端点函数定义
# ==================================================

# 产品管理端点
@get(
    "",  # 路径会与 Router 的 path 组合
    summary="获取产品列表",
    description="获取所有产品列表 - 支持分页和过滤"
)
async def get_products(
    page: int = 1, 
    limit: int = 100,
    category: Optional[str] = None,
    in_stock: Optional[bool] = None
) -> dict:
    """获取产品列表 - 支持分页和过滤"""
    # 过滤逻辑
    filtered_products = products_db
    
    if category:
        filtered_products = [p for p in filtered_products if p.category == category]
    
    if in_stock is not None:
        if in_stock:
            filtered_products = [p for p in filtered_products if p.stock > 0]
        else:
            filtered_products = [p for p in filtered_products if p.stock == 0]
    
    # 分页逻辑
    total = len(filtered_products)
    start = (page - 1) * limit
    end = start + limit
    products_page = filtered_products[start:end]
    
    return {
        "products": products_page,
        "pagination": {
            "page": page,
            "limit": limit,
            "total": total,
            "pages": (total + limit - 1) // limit
        },
        "filters": {
            "category": category,
            "in_stock": in_stock
        }
    }


@get(
    "/{product_id:int}",
    summary="获取单个产品",
    description="根据产品ID获取产品信息"
)
async def get_product(product_id: int) -> Product:
    """根据ID获取产品"""
    for product in products_db:
        if product.id == product_id:
            return product
    raise HTTPException(status_code=404, detail="产品未找到")


# 产品分类端点
@get(
    "",
    summary="获取产品分类",
    description="获取所有产品分类及统计"
)
async def get_categories() -> dict:
    """获取产品分类统计"""
    categories = {}
    for product in products_db:
        category = product.category
        if category not in categories:
            categories[category] = {
                "name": category,
                "count": 0,
                "in_stock_count": 0,
                "avg_price": 0.0,
                "price_range": {"min": float('inf'), "max": 0.0}
            }
        
        cat_data = categories[category]
        cat_data["count"] += 1
        if product.stock > 0:
            cat_data["in_stock_count"] += 1
        
        # 价格统计
        if product.price < cat_data["price_range"]["min"]:
            cat_data["price_range"]["min"] = product.price
        if product.price > cat_data["price_range"]["max"]:
            cat_data["price_range"]["max"] = product.price
    
    # 计算平均价格
    for category in categories.values():
        if category["count"] > 0:
            total_price = sum(p.price for p in products_db if p.category == category["name"])
            category["avg_price"] = round(total_price / category["count"], 2)
    
    return {
        "categories": list(categories.values()),
        "total_categories": len(categories),
        "total_products": len(products_db)
    }


# 测试工具端点
@get(
    "/products/bulk/{count:int}",
    summary="批量获取产品",
    description="获取指定数量的产品数据 - 用于压力测试"
)
async def get_bulk_products(count: int) -> dict:
    """批量获取产品数据 - 用于测试大量数据的传输和显示"""
    if count > 5000:
        raise HTTPException(status_code=400, detail="数量不能超过5000条")
    
    # 如果请求的数量超过现有数据，生成更多数据
    if count > len(products_db):
        additional_products = generate_large_product_data(count - len(products_db))
        # 调整ID避免冲突
        for i, product in enumerate(additional_products):
            # 注意：由于msgspec.Struct是不可变的，我们需要创建新的产品实例
            new_product = Product(
                id=len(products_db) + i + 1,
                name=product.name,
                price=product.price,
                category=product.category,
                brand=product.brand,
                stock=product.stock,
                description=product.description,
                weight=product.weight,
                dimensions=product.dimensions,
                color=product.color,
                material=product.material,
                origin=product.origin,
                warranty=product.warranty
            )
            products_db.append(new_product)
    
    selected_products = products_db[:count]
    
    return {
        "products": selected_products,
        "meta": {
            "count": len(selected_products),
            "requested": count,
            "total_in_db": len(products_db),
            "data_size_estimate": f"{len(str(selected_products)) / 1024:.2f} KB"
        }
    }


@get(
    "/large-data",
    summary="大数据测试端点",
    description="生成指定大小的数据用于测试前端显示限制"
)
async def get_large_data(size_kb: int = 100) -> dict:
    """生成指定大小的数据用于测试前端显示限制"""
    if size_kb > 1000:
        raise HTTPException(status_code=400, detail="数据大小不能超过1000KB")
    
    # 计算需要生成的字符数（约 1KB = 1024 字符）
    target_chars = size_kb * 1024
    
    # 生成重复的文本数据
    base_text = "这是一个用于测试大数据显示的示例文本。包含中文和英文字符以及数字1234567890。" * 10
    repeat_count = max(1, target_chars // len(base_text))
    large_data = base_text * repeat_count
    
    # 裁剪到目标大小
    large_data = large_data[:target_chars]
    
    actual_size = len(large_data.encode('utf-8'))
    actual_kb = actual_size / 1024
    
    return {
        "message": f"大数据测试端点 - {actual_kb:.1f}KB",
        "requested_size_kb": size_kb,
        "actual_size_kb": round(actual_kb, 2),
        "actual_size_bytes": actual_size,
        "data": large_data,
        "meta": {
            "purpose": "测试前端大数据显示限制",
            "raw_display_test": "请在Raw标签页中查看完整数据",
            "timestamp": datetime.now().isoformat()
        }
    }


# ==================================================
# 创建路由器并注册端点
# ==================================================

# 主要产品路由器 - /api/products
products_router = Router(
    path="/api/products",
    tags=["产品管理"],
    route_handlers=[get_products, get_product]
)

# 产品分类路由器 - /api/categories  
categories_router = Router(
    path="/api/categories",
    tags=["产品管理"],
    route_handlers=[get_categories]
)

# 测试工具路由器 - /api/test
test_router = Router(
    path="/api/test",
    tags=["测试工具"],
    route_handlers=[get_bulk_products, get_large_data]
)


# ==================================================
# 导出路由器
# ==================================================

# 导出所有产品相关的路由器
product_routes = [
    products_router,     # /api/products/*
    categories_router,   # /api/categories
    test_router,         # /api/test/*
]
