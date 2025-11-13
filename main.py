from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import os
import logging

# 导入配置管理器
from app.config import get_config

# 获取配置
config = get_config()

# 配置日志
log_level = getattr(logging, config.get('logging.level', 'INFO').upper())
logging.basicConfig(
    level=log_level,
    format=config.get('logging.format', '%(asctime)s - %(name)s - %(levelname)s - %(message)s')
)

logger = logging.getLogger(__name__)

# 导入API路由
from app.api.article_search import router as article_search_router, index_manager

# 创建FastAPI应用实例
app = FastAPI(
    title=config.get('app.name', 'BeeSearch API'),
    description="基于Whoosh的文章搜索系统",
    version=config.get('app.version', '1.0.0'),
    docs_url="/docs",
    redoc_url="/redoc",
    debug=config.get('app.debug', False)
)

# 配置CORS中间件
if config.get('cors.enabled', True):
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.get('cors.allow_origins', ["*"]),
        allow_credentials=config.get('cors.allow_credentials', True),
        allow_methods=config.get('cors.allow_methods', ["*"]),
        allow_headers=config.get('cors.allow_headers', ["*"]),
    )

# 注册API路由
app.include_router(article_search_router)

# 根路径
@app.get("/")
async def root():
    return {"message": f"欢迎使用{config.get('app.name', 'BeeSearch')} API"}

# 健康检查端点
@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": config.get('app.name', 'BeeSearch')}

# 配置信息端点
@app.get("/config")
async def get_config_info():
    """获取服务配置信息（敏感信息已过滤）"""
    safe_config = {
        "app": {
            "name": config.get('app.name'),
            "version": config.get('app.version'),
            "debug": config.get('app.debug')
        },
        "analyzer": {
            "type": config.get('analyzer.type')
        },
        "search": {
            "write_batch_size": config.get('search.write_batch_size'),
            "default_per_page": config.get('search.default_per_page'),
            "max_per_page": config.get('search.max_per_page')
        }
    }
    return safe_config

# 启动事件
@app.on_event("startup")
async def startup_event():
    logger.info(f"启动 {config.get('app.name', 'BeeSearch')} 服务")
    logger.info(f"配置加载自: {config.config_path}")
    logger.info(f"分析器类型: {config.get('analyzer.type', 'remote')}")
    logger.info(f"远程分词服务: {config.get('analyzer.remote_service.base_url')}")
    
    # 在这里可以添加应用启动时需要执行的初始化代码
    # 初始化索引管理器
    index_manager.init_app(app)

# 关闭事件
@app.on_event("shutdown")
async def shutdown_event():
    logger.info(f"关闭 {config.get('app.name', 'BeeSearch')} 服务")
    # 在这里可以添加应用关闭时需要执行的清理代码
    pass

if __name__ == "__main__":
    # 从配置获取服务参数，支持环境变量覆盖
    host = config.get('app.host', '0.0.0.0')
    port = int(os.environ.get('PORT', config.get('app.port', 8000)))  # 环境变量优先
    reload = config.get('app.reload', False)
    
    logger.info(f"启动服务: {host}:{port}")
    logger.info(f"配置来源: {config.config_path}")
    if 'PORT' in os.environ:
        logger.info(f"使用环境变量端口: {port}")
    
    uvicorn.run("main:app", host=host, port=port, reload=reload)