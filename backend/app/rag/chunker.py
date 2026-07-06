"""文档分块策略"""

from typing import List
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from config import settings
from app.utils.logger import logger


def create_text_splitter(
    chunk_size: int = None,
    chunk_overlap: int = None,
) -> RecursiveCharacterTextSplitter:
    """创建文本分块器"""
    return RecursiveCharacterTextSplitter(
        chunk_size=chunk_size or settings.CHUNK_SIZE,
        chunk_overlap=chunk_overlap or settings.CHUNK_OVERLAP,
        length_function=len,
        separators=["\n\n", "\n", "。", "！", "？", "；", "，", " ", ""],
        is_separator_regex=False,
    )


def split_documents(
    documents: List[Document],
    chunk_size: int = None,
    chunk_overlap: int = None,
) -> List[Document]:
    """
    智能分块
    - 使用递归字符分割器
    - 优先在句子边界分割（中文标点优先）
    """
    splitter = create_text_splitter(chunk_size, chunk_overlap)
    chunks = splitter.split_documents(documents)
    logger.info(f"分块完成: {len(documents)} 个文档 → {len(chunks)} 个块")
    return chunks


def get_chunk_stats(chunks: List[Document]) -> dict:
    """获取分块统计信息"""
    if not chunks:
        return {"total": 0, "avg_length": 0, "min_length": 0, "max_length": 0}

    lengths = [len(c.page_content) for c in chunks]
    return {
        "total": len(chunks),
        "avg_length": sum(lengths) // len(lengths),
        "min_length": min(lengths),
        "max_length": max(lengths),
    }
