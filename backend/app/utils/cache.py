"""缓存工具 - 基于 diskcache 的持久化缓存"""

import hashlib
import json
from functools import wraps
from typing import Optional, Any, Callable
import diskcache
from config import settings
from app.utils.logger import logger

# 初始化缓存
cache = diskcache.Cache(settings.CHROMA_PERSIST_DIR.replace("chroma", "cache"))


def cache_key(*args, **kwargs) -> str:
    """生成缓存键"""
    raw = json.dumps({"args": args, "kwargs": kwargs}, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode()).hexdigest()


def cached(ttl: int = 3600):
    """缓存装饰器 - TTL 秒数"""
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            key = f"{func.__name__}:{cache_key(*args, **kwargs)}"
            result = cache.get(key)
            if result is not None:
                logger.debug(f"缓存命中: {key[:50]}...")
                return result
            result = await func(*args, **kwargs)
            if result is not None:
                cache.set(key, result, expire=ttl)
                logger.debug(f"缓存写入: {key[:50]}...")
            return result
        return wrapper
    return decorator


def invalidate_cache(pattern: str = "*"):
    """清除匹配模式的缓存"""
    count = 0
    for key in list(cache.iterkeys()):
        if pattern == "*" or pattern in key:
            cache.delete(key)
            count += 1
    logger.info(f"已清除 {count} 条缓存 (pattern={pattern})")


def get_cache_stats() -> dict:
    """获取缓存统计"""
    return {
        "size": len(cache),
        "volume_bytes": cache.volume(),
    }
