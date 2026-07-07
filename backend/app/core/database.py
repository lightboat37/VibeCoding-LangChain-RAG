"""数据库连接管理 - 支持 SQLite / MySQL"""

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy import event, text
from config import settings
import os

# 检测数据库类型
_is_sqlite = "sqlite" in settings.DATABASE_URL
_is_mysql = "mysql" in settings.DATABASE_URL or "asyncmy" in settings.DATABASE_URL

# SQLite：确保目录存在
if _is_sqlite:
    db_path = settings.DATABASE_URL.replace("sqlite+aiosqlite:///", "")
    os.makedirs(os.path.dirname(db_path), exist_ok=True)

# 压测模式下关闭 SQL echo
_echo = False if settings.STRESS_TEST_MODE else settings.DEBUG

# ==================== 引擎配置 ====================

if _is_mysql:
    # MySQL 连接池配置（asyncmy 驱动）
    # 注意：多 worker 时每个 worker 独立创建连接池，总连接数 = workers × (pool_size + max_overflow)
    engine = create_async_engine(
        settings.DATABASE_URL,
        echo=_echo,
        pool_size=30,           # 每 worker 常驻连接（4 workers = 120）
        max_overflow=50,        # 每 worker 溢出连接（峰值 80 per worker = 320 total）
        pool_recycle=1800,      # 30 分钟回收
        pool_pre_ping=True,     # 使用前检查有效性
        pool_timeout=30,        # 等待连接超时
        connect_args={
            "charset": "utf8mb4",
        },
    )
elif _is_sqlite:
    engine = create_async_engine(
        settings.DATABASE_URL,
        echo=_echo,
        connect_args={"check_same_thread": False},
    )

    # SQLite WAL 模式：允许并发读写，大幅减少写锁冲突
    @event.listens_for(engine.sync_engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA journal_mode=WAL;")
        cursor.execute("PRAGMA synchronous=NORMAL;")
        cursor.execute("PRAGMA busy_timeout=5000;")
        cursor.close()
else:
    engine = create_async_engine(settings.DATABASE_URL, echo=_echo)

# ==================== 会话工厂 ====================

async_session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    """声明式基类"""
    pass


async def get_db() -> AsyncSession:
    """FastAPI 依赖 - 获取数据库会话"""
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db():
    """初始化数据库 - 创建所有表"""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
