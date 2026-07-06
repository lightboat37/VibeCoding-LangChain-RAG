"""会话相关 Pydantic 模型"""

from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field, field_validator


def _to_str(v: Any) -> str:
    if isinstance(v, datetime):
        if v.tzinfo is None:
            return v.isoformat() + "Z"
        return v.isoformat()
    return str(v)


class ConversationCreate(BaseModel):
    """创建会话请求"""
    title: str = Field(default="新对话", max_length=200)


class ConversationUpdate(BaseModel):
    """更新会话标题"""
    title: str = Field(..., max_length=200)


class MessageSchema(BaseModel):
    """消息"""
    id: int
    conversation_id: int
    role: str
    content: str
    sources: str | None = None
    token_count: int = 0
    created_at: str

    model_config = {"from_attributes": True}

    @field_validator("created_at", mode="before")
    @classmethod
    def coerce_dt(cls, v: Any) -> str:
        return _to_str(v)


class ConversationDetail(BaseModel):
    """会话详情（含消息列表）"""
    id: int
    user_id: int
    title: str
    created_at: str
    updated_at: str
    messages: list[MessageSchema] = []

    model_config = {"from_attributes": True}

    @field_validator("created_at", "updated_at", mode="before")
    @classmethod
    def coerce_dt(cls, v: Any) -> str:
        return _to_str(v)


class ConversationListItem(BaseModel):
    """会话列表项（不含消息）"""
    id: int
    user_id: int
    title: str
    created_at: str
    updated_at: str
    message_count: int = 0

    model_config = {"from_attributes": True}

    @field_validator("created_at", "updated_at", mode="before")
    @classmethod
    def coerce_dt(cls, v: Any) -> str:
        return _to_str(v)
