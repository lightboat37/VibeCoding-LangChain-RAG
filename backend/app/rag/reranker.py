"""Rerank 重排序 - 使用阿里云百炼 Rerank API"""

from typing import List, Tuple
from dashscope import TextReRank
from langchain_core.documents import Document
from config import settings
from app.utils.logger import logger


async def rerank_documents(
    query: str,
    documents: List[Document],
    top_n: int = 3,
) -> List[Document]:
    """
    对检索结果进行 Rerank 重排序
    使用百炼 TextReRank API 对候选文档重新打分
    """
    if not documents:
        return []

    if len(documents) <= top_n:
        return documents

    # 提取文档内容
    doc_texts = [doc.page_content for doc in documents]

    try:
        # 调用百炼 Rerank API
        result = TextReRank.call(
            model="gte-rerank",  # 百炼 Rerank 模型
            query=query,
            documents=doc_texts,
            top_n=top_n,
            api_key=settings.DASHSCOPE_API_KEY,
        )

        if result.status_code == 200 and result.output and result.output.get("results"):
            # 按 Rerank 分数重排
            reranked = []
            for item in result.output["results"]:
                idx = item.get("index", 0)
                relevance_score = item.get("relevance_score", 0)
                if idx < len(documents):
                    doc = documents[idx]
                    doc.metadata["rerank_score"] = relevance_score
                    reranked.append(doc)

            logger.debug(f"Rerank: {len(documents)} → {len(reranked)} 个片段")
            return reranked[:top_n]
        else:
            logger.warning(f"Rerank API 返回异常: {result.message}, 回退到 Top-K")
            return documents[:top_n]

    except Exception as e:
        logger.error(f"Rerank 失败: {e}, 回退到 Top-K")
        # 如果 Rerank 不可用，回退到原始排序取 Top-N
        return documents[:top_n]
