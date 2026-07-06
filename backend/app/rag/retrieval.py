"""检索链 - Query 改写 → 向量检索 → Rerank"""

from typing import List, Optional
from dashscope import Generation
from langchain_core.documents import Document
from config import settings
from app.rag.embeddings import embeddings
from app.rag.vector_store import search_similar
from app.rag.reranker import rerank_documents
from app.utils.logger import logger


async def rewrite_query(query: str, history: str = "") -> str:
    """
    Query 改写 - 结合对话历史进行指代消解
    例如: "它的价格呢?" → "iPhone 15 的价格是多少?"
    """
    if not history or len(history.strip()) < 10:
        return query

    prompt = f"""你是一个查询改写助手。根据对话历史，将用户的问题改写为独立、完整的查询。
注意：只输出改写后的查询，不要添加任何说明。

对话历史：
{history[-1000:]}

用户当前问题：{query}

改写后的查询："""

    try:
        response = Generation.call(
            model="qwen-turbo",  # 使用便宜模型做改写
            prompt=prompt,
            api_key=settings.DASHSCOPE_API_KEY,
            result_format="message",
            max_tokens=100,
            temperature=0.1,
        )

        if response.status_code == 200:
            rewritten = response.output.choices[0].message.content.strip()
            # 确保改写结果不太离谱
            if 3 < len(rewritten) < 500:
                logger.debug(f"Query 改写: '{query}' → '{rewritten}'")
                return rewritten
        return query

    except Exception as e:
        logger.warning(f"Query 改写失败: {e}, 使用原始查询")
        return query


async def retrieve_relevant_chunks(
    query: str,
    history: str = "",
    top_k: int = 5,
    use_rerank: bool = True,
) -> List[Document]:
    """
    完整检索流程:
    1. Query 改写（指代消解）
    2. 查询向量化
    3. ChromaDB 向量检索
    4. Rerank 重排序
    """
    # 1. Query 改写
    rewritten_query = await rewrite_query(query, history)
    logger.info(f"检索查询: {rewritten_query[:80]}...")

    # 2. 向量化查询
    query_embedding = await embeddings.aembed_query(rewritten_query)

    # 3. 向量检索（多取一些，给 Rerank 留空间）
    search_k = top_k * 3 if use_rerank else top_k
    documents = await search_similar(query_embedding, top_k=search_k)

    if not documents:
        logger.warning(f"未检索到相关文档")
        return []

    # 4. Rerank 重排序
    if use_rerank and len(documents) > top_k:
        documents = await rerank_documents(query, documents, top_n=top_k)

    # 记录检索结果
    for i, doc in enumerate(documents):
        score = doc.metadata.get("rerank_score", doc.metadata.get("score", 0))
        title = doc.metadata.get("title", "未知")
        logger.debug(f"  [{i+1}] {title} (score={score:.4f}): {doc.page_content[:60]}...")

    return documents
