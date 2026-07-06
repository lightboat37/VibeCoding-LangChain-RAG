"""中间件 - CORS、请求日志、限流"""

import time
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from app.utils.logger import logger


def setup_cors(app: FastAPI):
    """配置 CORS 跨域"""
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # 开发阶段允许所有来源，生产环境应限制
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """请求日志中间件"""

    async def dispatch(self, request: Request, call_next):
        start_time = time.time()
        response = await call_next(request)
        duration = time.time() - start_time

        logger.info(
            f"{request.method} {request.url.path} "
            f"-> {response.status_code} "
            f"({duration:.3f}s)"
        )
        return response


def setup_middleware(app: FastAPI):
    """注册所有中间件"""
    setup_cors(app)
    app.add_middleware(RequestLoggingMiddleware)
