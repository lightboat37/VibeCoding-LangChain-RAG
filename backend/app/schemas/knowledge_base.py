"""知识库相关 Pydantic 模型"""

from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field, field_validator


def _to_str(v: Any) -> str:
    if isinstance(v, datetime):
        if v.tzinfo is None:
            return v.isoformat() + "Z"
        return v.isoformat()
    return str(v)


class DocumentListItem(BaseModel):
    """文档列表项"""
    id: int
    title: str
    description: str | None = None
    file_name: str
    file_type: str | None = None
    file_size: int | None = None
    chunk_count: int
    status: str
    error_message: str | None = None
    uploaded_by: int | None = None
    created_at: str
    updated_at: str

    model_config = {"from_attributes": True}

    @field_validator("created_at", "updated_at", mode="before")
    @classmethod
    def coerce_dt(cls, v: Any) -> str:
        return _to_str(v)


class DocumentDetail(DocumentListItem):
    """文档详情"""
    pass


class DocumentStatusResponse(BaseModel):
    """文档处理状态"""
    id: int
    status: str
    chunk_count: int
    error_message: str | None = None


class KBStats(BaseModel):
    """知识库统计"""
    total_documents: int
    completed_documents: int
    processing_documents: int
    failed_documents: int
    total_chunks: int


class PaginatedResponse(BaseModel):
    """分页响应"""
    items: list
    total: int
    page: int
    page_size: int
    total_pages: int
