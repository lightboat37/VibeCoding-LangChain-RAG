"""
LangChain RAG 企业级知识库问答系统 - FastAPI 入口
启动: uvicorn main:app --reload --host 0.0.0.0 --port 8000
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from config import settings
from app.core.database import init_db, async_session_factory
from app.core.middleware import setup_middleware
from app.core.security import hash_password
from app.models.user import User
from app.utils.logger import logger

# 导入路由
from app.api.auth import router as auth_router
from app.api.conversations import router as conversations_router
from app.api.chat import router as chat_router
from app.api.knowledge_base import router as kb_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时
    logger.info("=" * 60)
    logger.info("LangChain RAG 企业级知识库问答系统 启动中...")
    logger.info("=" * 60)

    # 初始化数据库
    await init_db()
    logger.info("数据库表已就绪")

    # 创建默认管理员账号
    await create_default_admin()
    logger.info("默认管理员账号已就绪 (admin/123456)")

    # 初始化 ChromaDB
    from app.rag.vector_store import get_kb_collection
    get_kb_collection()
    logger.info(f"ChromaDB 向量库已就绪")

    # 压力测试 Mock 模式
    if settings.STRESS_TEST_MODE:
        import os as _os
        _mock_file = _os.path.join(_os.path.dirname(__file__), "tests", "load", "mock_dashscope.py")
        if _os.path.exists(_mock_file):
            import importlib.util as _util
            _spec = _util.spec_from_file_location("mock_dashscope", _mock_file)
            _mock = _util.module_from_spec(_spec)
            _spec.loader.exec_module(_mock)
            _mock.install()
            logger.info("[MOCK] STRESS_TEST_MODE: DashScope API Mock 已启用")

    # 验证 API Key
    if settings.DASHSCOPE_API_KEY == "your_api_key_here":
        logger.warning("⚠ 请在 .env 文件中配置 DASHSCOPE_API_KEY!")
    else:
        logger.info(f"LLM 模型: {settings.LLM_MODEL} | Embedding: {settings.EMBEDDING_MODEL}")

    logger.info(f"服务地址: http://{settings.HOST}:{settings.PORT}")
    logger.info(f"API 文档: http://{settings.HOST}:{settings.PORT}/docs")
    logger.info("=" * 60)

    yield

    # 关闭时
    logger.info("系统正在关闭...")


async def create_default_admin():
    """创建默认管理员账号 (admin/123456)"""
    from sqlalchemy import select

    async with async_session_factory() as db:
        result = await db.execute(select(User).where(User.username == "admin"))
        admin = result.scalar_one_or_none()

        if admin is None:
            admin = User(
                username="admin",
                email="admin@example.com",
                password_hash=hash_password("123456"),
                is_admin=True,
            )
            db.add(admin)
            await db.commit()
            logger.info("已创建默认管理员账号: admin / 123456")
        else:
            # 确保管理员权限
            if not admin.is_admin:
                admin.is_admin = True
                await db.commit()
                logger.info("已修复管理员权限")


# 创建 FastAPI 应用
app = FastAPI(
    title="LangChain RAG 企业级知识库问答系统",
    description="基于 LangChain + 阿里云百炼的电商商品知识库 RAG 问答系统",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# 注册中间件
setup_middleware(app)

# 注册路由
app.include_router(auth_router)
app.include_router(conversations_router)
app.include_router(chat_router)
app.include_router(kb_router)


# 全局异常处理
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    logger.error(f"未捕获异常: {exc}")
    return JSONResponse(
        status_code=500,
        content={"detail": "服务器内部错误，请稍后重试"},
    )


# 健康检查
@app.get("/api/health", tags=["系统"])
async def health_check():
    """健康检查接口"""
    from app.rag.vector_store import get_collection_stats
    chroma_stats = get_collection_stats()

    return {
        "status": "ok",
        "version": "1.0.0",
        "chroma_docs": chroma_stats.get("count", 0),
        "llm_model": settings.LLM_MODEL,
    }


# 根路由
@app.get("/", tags=["系统"])
async def root():
    return {
        "name": "LangChain RAG 企业级知识库问答系统",
        "version": "1.0.0",
        "docs": "/docs",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
    )
