"""Embedding 封装 - 阿里云百炼 DashScope"""

from typing import List
from dashscope import TextEmbedding
from config import settings
from app.utils.logger import logger


class DashScopeEmbeddings:
    """阿里云百炼 Embedding 封装，兼容 LangChain 接口"""

    def __init__(
        self,
        model: str = None,
        api_key: str = None,
    ):
        self.model = model or settings.EMBEDDING_MODEL
        self.api_key = api_key or settings.DASHSCOPE_API_KEY
        self._dimension = 1024  # text-embedding-v3 默认维度

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """批量文本向量化"""
        embeddings = []
        for text in texts:
            resp = TextEmbedding.call(
                model=self.model,
                input=text,
                api_key=self.api_key,
            )
            if resp.status_code == 200:
                embeddings.append(resp.output["embeddings"][0]["embedding"])
            else:
                logger.error(f"Embedding 失败: {resp.message}")
                raise RuntimeError(f"Embedding API 错误: {resp.message}")
        return embeddings

    def embed_query(self, text: str) -> List[float]:
        """单条查询文本向量化"""
        resp = TextEmbedding.call(
            model=self.model,
            input=text,
            api_key=self.api_key,
        )
        if resp.status_code == 200:
            return resp.output["embeddings"][0]["embedding"]
        else:
            logger.error(f"Embedding 失败: {resp.message}")
            raise RuntimeError(f"Embedding API 错误: {resp.message}")

    async def aembed_documents(self, texts: List[str]) -> List[List[float]]:
        """异步批量向量化"""
        import asyncio
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self.embed_documents, texts)

    async def aembed_query(self, text: str) -> List[float]:
        """异步单条向量化"""
        import asyncio
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self.embed_query, text)


# 全局 Embedding 实例
embeddings = DashScopeEmbeddings()
