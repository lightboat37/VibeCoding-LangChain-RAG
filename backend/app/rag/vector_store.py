"""向量数据库操作 - ChromaDB"""

from typing import List, Optional
import chromadb
from chromadb.config import Settings as ChromaSettings
from langchain_core.documents import Document
from config import settings
from app.utils.logger import logger

# 全局 ChromaDB 客户端
_chroma_client: Optional[chromadb.PersistentClient] = None
_kb_collection: Optional[chromadb.Collection] = None


def get_chroma_client() -> chromadb.PersistentClient:
    """获取 ChromaDB 客户端（单例）"""
    global _chroma_client
    if _chroma_client is None:
        import os
        os.makedirs(settings.CHROMA_PERSIST_DIR, exist_ok=True)
        _chroma_client = chromadb.PersistentClient(
            path=settings.CHROMA_PERSIST_DIR,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        logger.info(f"ChromaDB 客户端已初始化: {settings.CHROMA_PERSIST_DIR}")
    return _chroma_client


def get_kb_collection() -> chromadb.Collection:
    """获取知识库 Collection"""
    global _kb_collection
    if _kb_collection is None:
        client = get_chroma_client()
        _kb_collection = client.get_or_create_collection(
            name="ecommerce_knowledge_base",
            metadata={"hnsw:space": "cosine"},
        )
        logger.info(f"Collection 已就绪: ecommerce_knowledge_base")
    return _kb_collection


async def add_documents_to_store(
    doc_id: int,
    chunks: List[Document],
    embeddings_list: List[List[float]],
) -> int:
    """批量添加文档块到向量库"""
    collection = get_kb_collection()

    ids = [f"doc_{doc_id}_chunk_{i}" for i in range(len(chunks))]
    documents = [chunk.page_content for chunk in chunks]
    metadatas = [
        {
            "doc_id": doc_id,
            "chunk_index": i,
            **chunk.metadata,
        }
        for i, chunk in enumerate(chunks)
    ]

    # 批量插入
    collection.add(
        ids=ids,
        embeddings=embeddings_list,
        documents=documents,
        metadatas=metadatas,
    )

    logger.info(f"已添加 {len(chunks)} 个向量块 (doc_id={doc_id})")
    return len(chunks)


async def search_similar(
    query_embedding: List[float],
    top_k: int = 5,
    filter_doc_ids: Optional[List[int]] = None,
) -> List[Document]:
    """向量相似度搜索"""
    collection = get_kb_collection()

    where_filter = None
    if filter_doc_ids:
        where_filter = {"doc_id": {"$in": filter_doc_ids}}

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        where=where_filter,
        include=["documents", "metadatas", "distances"],
    )

    documents = []
    if results["ids"] and results["ids"][0]:
        for i in range(len(results["ids"][0])):
            metadata = results["metadatas"][0][i] if results["metadatas"] else {}
            metadata["score"] = 1 - results["distances"][0][i]  # cosine distance → similarity
            doc = Document(
                page_content=results["documents"][0][i] if results["documents"] else "",
                metadata=metadata,
            )
            documents.append(doc)

    logger.debug(f"检索到 {len(documents)} 个相似片段 (top_k={top_k})")
    return documents


async def delete_document_vectors(doc_id: int) -> int:
    """删除指定文档的所有向量"""
    collection = get_kb_collection()

    # 查询该文档的所有 chunk
    results = collection.get(
        where={"doc_id": doc_id},
        include=[],
    )

    if results["ids"]:
        collection.delete(ids=results["ids"])
        logger.info(f"已删除文档向量: doc_id={doc_id}, 共 {len(results['ids'])} 条")
        return len(results["ids"])

    return 0


def get_collection_stats() -> dict:
    """获取 Collection 统计"""
    collection = get_kb_collection()
    return {
        "name": collection.name,
        "count": collection.count(),
    }
