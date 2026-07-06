"""认证相关 Pydantic 模型"""

from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field, field_validator


class UserRegister(BaseModel):
    """用户注册请求"""
    username: str = Field(..., min_length=2, max_length=50, description="用户名")
    email: str | None = Field(None, max_length=100, description="邮箱")
    password: str = Field(..., min_length=6, max_length=128, description="密码")


class UserLogin(BaseModel):
    """用户登录请求"""
    username: str = Field(..., description="用户名")
    password: str = Field(..., description="密码")


class ChangePassword(BaseModel):
    """修改密码请求"""
    old_password: str = Field(..., description="旧密码")
    new_password: str = Field(..., min_length=6, max_length=128, description="新密码")


class TokenResponse(BaseModel):
    """Token 响应"""
    access_token: str
    token_type: str = "bearer"


def _to_str(v: Any) -> str:
    """将 datetime 转为带时区的 ISO 字符串"""
    if isinstance(v, datetime):
        if v.tzinfo is None:
            # naive datetime 来自 SQLite UTC，加 Z 标记让浏览器自动转本地时间
            return v.isoformat() + "Z"
        return v.isoformat()
    return str(v)


class UserInfo(BaseModel):
    """用户信息响应"""
    id: int
    username: str
    email: str | None
    is_admin: bool
    is_active: bool
    created_at: str

    model_config = {"from_attributes": True}

    @field_validator("created_at", mode="before")
    @classmethod
    def coerce_datetime(cls, v: Any) -> str:
        return _to_str(v)


class MessageResponse(BaseModel):
    """通用消息响应"""
    message: str
