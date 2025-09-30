# ==================================================
# 用户管理相关端点 - 使用 Router 分层
# ==================================================

"""
用户管理相关的所有端点
使用 LiteStar Router 实现路由分层和组织
"""

from typing import List, Optional
from litestar import Router, get, post, put, delete
from litestar.exceptions import HTTPException

from models import User, UserCreate, UserUpdate

# ==================================================
# 内存数据存储（演示用途）
# ==================================================

# 模拟用户数据存储
users_db: List[User] = [
    User(id=1, name="张三", email="zhangsan@example.com", age=25),
    User(id=2, name="李四", email="lisi@example.com", age=30),
    User(id=3, name="王五", email="wangwu@example.com", age=35),
]

# 用于生成新用户ID的计数器
user_id_counter = len(users_db)

# ==================================================
# 用户管理端点函数定义
# ==================================================

@get(
    "",  # 完整路径: /api/users
    summary="获取用户列表",
    description="获取所有用户的列表信息"
)
async def get_users(
    page: int = 1,
    limit: int = 10
) -> dict:
    """获取用户列表 - 支持分页"""
    total = len(users_db)
    start = (page - 1) * limit
    end = start + limit
    users_page = users_db[start:end]
    
    return {
        "users": users_page,
        "pagination": {
            "page": page,
            "limit": limit,
            "total": total,
            "pages": (total + limit - 1) // limit
        }
    }

@get(
    "/{user_id:int}",  # 完整路径: /api/users/{user_id}
    summary="获取单个用户",
    description="根据用户ID获取特定用户信息"
)
async def get_user(user_id: int) -> User:
    """根据ID获取用户"""
    for user in users_db:
        if user.id == user_id:
            return user
    raise HTTPException(status_code=404, detail="用户未找到")

@post(
    "",  # 完整路径: /api/users
    summary="创建新用户",
    description="创建一个新的用户账户",
    status_code=201
)
async def create_user(user_data: UserCreate) -> User:
    """创建新用户"""
    global user_id_counter
    user_id_counter += 1
    
    # 检查邮箱是否已存在
    for existing_user in users_db:
        if existing_user.email == user_data.email:
            raise HTTPException(status_code=400, detail="邮箱已存在")
    
    # 由于使用 msgspec.Struct，直接创建新用户
    new_user = User(
        id=user_id_counter,
        name=user_data.name,
        email=user_data.email,
        age=user_data.age
    )
    
    users_db.append(new_user)
    return new_user

@put(
    "/{user_id:int}",  # 完整路径: /api/users/{user_id}
    summary="更新用户信息",
    description="更新指定用户的信息"
)
async def update_user(user_id: int, user_data: UserUpdate) -> User:
    """更新用户信息"""
    for i, user in enumerate(users_db):
        if user.id == user_id:
            # 如果更新邮箱，检查是否与其他用户冲突
            if user_data.email and user_data.email != user.email:
                for other_user in users_db:
                    if other_user.id != user_id and other_user.email == user_data.email:
                        raise HTTPException(status_code=400, detail="邮箱已被其他用户使用")
            
            # 更新用户信息（只更新提供的字段）
            updated_user = User(
                id=user.id,
                name=user_data.name if user_data.name is not None else user.name,
                email=user_data.email if user_data.email is not None else user.email,
                age=user_data.age if user_data.age is not None else user.age
            )
            
            users_db[i] = updated_user
            return updated_user
    
    raise HTTPException(status_code=404, detail="用户未找到")

@delete(
    "/{user_id:int}",  # 完整路径: /api/users/{user_id}
    summary="删除用户",
    description="删除指定的用户账户",
    status_code=204
)
async def delete_user(user_id: int) -> None:
    """删除用户"""
    for i, user in enumerate(users_db):
        if user.id == user_id:
            users_db.pop(i)
            return
    
    raise HTTPException(status_code=404, detail="用户未找到")

# ==================================================
# 创建用户管理路由器
# ==================================================

users_router = Router(
    path="/api/users",
    tags=["用户管理"],
    route_handlers=[
        get_users,
        get_user,
        create_user,
        update_user,
        delete_user
    ]
)

# ==================================================
# 导出路由器
# ==================================================

user_routes = [users_router]
