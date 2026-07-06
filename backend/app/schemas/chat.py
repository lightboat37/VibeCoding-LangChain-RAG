"""聊天相关 Pydantic 模型"""

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """聊天请求"""
    message: str = Field(..., min_length=1, description="用户问题")


class SourceInfo(BaseModel):
    """知识库引用来源"""
    doc_title: str
    chunk_text: str
    score: float


class ChatResponse(BaseModel):
    """聊天响应（非流式）"""
    conversation_id: int
    message: str
    sources: list[SourceInfo] = []
