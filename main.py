# ==================================================
# 导入依赖模块
# ==================================================

# 标准库导入
import base64       # Base64 编解码，用于 Basic Auth
import os           # 操作系统接口，用于环境变量
from pathlib import Path           # 路径操作

# LiteStar 框架相关导入
from litestar import Litestar, get, Response
from litestar.response import Redirect
from litestar.connection import ASGIConnection
from litestar.exceptions import HTTPException, NotAuthorizedException
from litestar.middleware.authentication import AbstractAuthenticationMiddleware, AuthenticationResult
from litestar.openapi import OpenAPIConfig
from litestar.openapi.spec import Contact, License, Server
from litestar.static_files import StaticFilesConfig


# ==================================================
# 应用配置类
# ==================================================

class Config:
    """
    应用程序配置类，统一管理所有配置项
    支持环境变量配置，便于部署到不同环境
    """
    def __init__(self):
        # 服务器配置
        self.host = os.getenv('HOST', '0.0.0.0')  # 监听地址，默认所有接口
        self.port = int(os.getenv('PORT', '8000'))  # 监听端口
        self.environment = os.getenv('ENVIRONMENT', 'development')  # 运行环境
        self.base_url = os.getenv('BASE_URL') or f"http://{self.host}:{self.port}"  # 基础URL
        self.debug = self.environment == 'development'  # 是否开启调试模式
        self.reload = self.environment == 'development'  # 是否开启热重载
        
        # 认证配置 - 支持环境变量设置
        self.auth_username = os.getenv('AUTH_USERNAME', 'hbxqx')  # 文档访问用户名
        self.auth_password = os.getenv('AUTH_PASSWORD', 'hbxqx')  # 文档访问密码
        
        # 规范化 base_url，移除末尾的斜杠（如果有的话）
        if self.base_url.endswith('/'):
            self.base_url = self.base_url[:-1]

        # OpenAPI 文档配置
        self.openapi_config = OpenAPIConfig(
            title="LiteStar Knife4j-Vue3 Demo",  # API 文档标题
            version="1.0.0",  # API 版本
            description="基于 LiteStar 框架的演示API，集成 Knife4j Vue3 作为文档界面",  # API 描述
            contact=Contact(  # 联系信息
                name="API Support",
                email="support@example.com"
            ),
            license=License(  # 许可证信息
                name="MIT",
                url="https://opensource.org/licenses/MIT"
            ),
            servers=[  # 服务器列表
                Server(
                    url=self.base_url,
                    description=f"{self.environment.title()}环境"
                )
            ]
        )

        # 静态文件服务配置（用于提供 Knife4j Vue3 前端资源）
        self.static_files_config = [
            StaticFilesConfig(
                path="/knife4j",  # URL 路径前缀
                directories=[Path(__file__).parent / "knife4j-vue3" / "dist"],  # 静态文件目录
                name="knife4j"  # 配置名称
            ),
        ]

# 实例化配置对象
config = Config()


# 从 routes 包导入业务端点
from routes import user_routes, product_routes, health_routes


# ==================================================
# 认证中间件
# ==================================================

class BasicAuthMiddleware(AbstractAuthenticationMiddleware):
    """
    HTTP Basic 认证中间件
    用于保护 API 文档和相关资源的访问
    """
    def __init__(self, app):
        super().__init__(app)
        # 从配置中获取认证信息
        self.username = config.auth_username  # 认证用户名
        self.password = config.auth_password  # 认证密码

    async def authenticate_request(self, connection: ASGIConnection) -> AuthenticationResult:
        """
        认证请求，对受保护的路径进行 Basic Auth 验证
        
        Args:
            connection: ASGI 连接对象
            
        Returns:
            认证结果
        """
        path = connection.url.path  # 获取请求路径
        
        # 定义需要保护的路径列表（所有文档相关路径）
        protected_paths = [
            "/api/doc",           # knife4j 文档界面
            "/knife4j",           # knife4j 静态资源
            "/docs",              # 标准 swagger 文档
            "/redoc",             # redoc 文档
            "/schema",            # OpenAPI schema
            "/swagger-resources", # swagger 资源配置
            "/v3/api-docs"        # SpringDoc 兼容端点
        ]
        
        # 检查当前路径是否需要保护
        is_protected = any(path.startswith(protected_path) for protected_path in protected_paths)
        if not is_protected:
            # 不受保护的路径，直接放行
            return AuthenticationResult(user=None, auth=None)
            
        # 获取认证头（Authorization 头）
        auth_header = connection.headers.get("authorization")
        
        # 检查是否提供了 Basic Auth 认证头
        if not auth_header or not auth_header.startswith("Basic "):
            # 未提供认证信息，返回 401 错误和 WWW-Authenticate 头
            raise NotAuthorizedException(
                detail="Authentication required",  # 错误详情
                headers={"WWW-Authenticate": "Basic realm='Knife4j Documentation'"}  # 要求认证的头
            )
            
        try:
            # 提取和解码认证凭据
            credentials = auth_header.split(" ", 1)[1]  # 获取 Base64 编码的凭据
            decoded_credentials = base64.b64decode(credentials).decode('utf-8')  # 解码
            username, password = decoded_credentials.split(":", 1)  # 分离用户名和密码
            
            # 验证用户名和密码
            if username != self.username or password != self.password:
                # 凭据不正确，返回 401 错误
                raise NotAuthorizedException(
                    detail="Invalid credentials",  # 错误详情
                    headers={"WWW-Authenticate": "Basic realm='Knife4j Documentation'"}  # 要求认证的头
                )
                
            # 认证成功，返回用户信息
            return AuthenticationResult(user={"username": username}, auth=auth_header)
                
        except Exception:
            # 认证格式错误，返回 401 错误
            raise NotAuthorizedException(
                detail="Invalid authentication format",  # 错误详情
                headers={"WWW-Authenticate": "Basic realm='Knife4j Documentation'"}  # 要求认证的头
            )


#region Knife4j 配置端点
# ==================================================
# Swagger/OpenAPI 配置相关端点
# ==================================================

# SpringDoc OpenAPI v3 compatibility endpoints
@get("/v3/api-docs/swagger-config", tags=["Swagger配置"], include_in_schema=False)
async def swagger_config_v3() -> dict:
    """Provide SpringDoc compatible swagger config"""
    return {
        "configUrl": "/swagger-resources/configuration/ui",
        "oauth2RedirectUrl": f"{config.base_url}/swagger-ui/oauth2-redirect.html",
        "useBasicAuthenticationWithAccessCodeGrant": False,
        "usePkceWithAuthorizationCodeGrant": False,
        "urls": [
            {
                "name": "default",
                "url": "/schema/openapi.json"
            }
        ]
    }


@get("/api/swagger-resources/configuration/ui", tags=["Swagger配置"], include_in_schema=False)
async def api_swagger_ui_config() -> dict:
    """Swagger UI configuration for knife4j"""
    return {
        "deepLinking": True,
        "displayOperationId": False,
        "defaultModelsExpandDepth": 1,
        "defaultModelExpandDepth": 1,
        "defaultModelRendering": "example",
        "displayRequestDuration": False,
        "docExpansion": "none",
        "filter": False,
        "operationsSorter": "alpha",
        "showExtensions": False,
        "showCommonExtensions": False,
        "tagsSorter": "alpha",
        "supportedSubmitMethods": ["get", "put", "post", "delete", "options", "head", "patch", "trace"],
        "validatorUrl": "",
        "apisSorter": "alpha",
        "jsonEditor": False,
        "showRequestHeaders": False,
        "supportHeaderParams": True,
        "supportTabularParams": True
    }


# Knife4j 文档路由
@get("/api/doc.html", tags=["Swagger配置"], include_in_schema=False)
async def swagger_ui() -> Response:
    """
    提供 Knife4j Vue3 Swagger UI 文档界面
    读取本地的 doc.html 文件并修正资源路径
    """
    # 构造 doc.html 文件路径
    doc_path = Path(__file__).parent / "knife4j-vue3" / "dist" / "doc.html"
    
    # 检查文件是否存在
    if not doc_path.exists():
        raise HTTPException(status_code=404, detail="Swagger UI not found")
    
    # 读取文件内容
    with open(doc_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 修正资源路径，指向正确的 OpenAPI 规范 URL 和静态资源路径
    content = content.replace('./webjars/', '/knife4j/webjars/')  # 修正 webjars 资源路径
    content = content.replace('./favicon.ico', '/knife4j/favicon.ico')  # 修正 favicon 路径
    
    # 返回 HTML 内容
    return Response(content=content, media_type="text/html")

#endregion

# ==================================================
# 应用程序配置
# ==================================================

# 创建 LiteStar 应用实例
app = Litestar(
    # 路由处理器列表
    route_handlers=[
        # 业务端点（从 routes 包导入）
        *user_routes,      # 用户管理相关端点
        *product_routes,   # 产品管理相关端点
        *health_routes,    # 健康检查端点
        # Swagger/OpenAPI 配置相关端点（仅保留实际使用的）
        swagger_config_v3,         # SpringDoc 配置
        api_swagger_ui_config,     # Swagger UI 配置
        swagger_ui,                # Knife4j 文档界面
    ],
    openapi_config=config.openapi_config,        # OpenAPI 配置
    static_files_config=config.static_files_config,  # 静态文件配置
    middleware=[BasicAuthMiddleware],  # 中间件列表（Basic 认证）
    debug=config.debug,                # 调试模式
)


# ==================================================
# 主程序入口
# ==================================================

if __name__ == "__main__":
    import uvicorn
    
    # 显示启动信息
    print(f"🚀 启动 LiteStar 应用")
    print(f"📡 环境: {config.environment}")
    print(f"🌐 地址: {config.base_url}")
    print(f"📖 文档: {config.base_url}/api/doc.html")
    
    # 启动 ASGI 服务器
    uvicorn.run(
        "main:app",           # 应用模块和实例名
        host=config.host,     # 监听地址
        port=config.port,     # 监听端口
        reload=config.reload, # 是否开启热重载（开发环境）
        log_level="info"      # 日志级别
    )
