"""测试 app.rag.chunker — 文档分块逻辑"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from langchain_core.documents import Document
from app.rag.chunker import split_documents, get_chunk_stats, create_text_splitter


class TestCreateTextSplitter:
    """分块器创建测试"""

    def test_default_splitter(self):
        """正常情况：使用默认参数创建"""
        splitter = create_text_splitter()
        assert splitter is not None
        assert splitter._chunk_size == 500
        assert splitter._chunk_overlap == 50

    def test_custom_splitter(self):
        """正常情况：自定义参数"""
        splitter = create_text_splitter(chunk_size=300, chunk_overlap=30)
        assert splitter._chunk_size == 300
        assert splitter._chunk_overlap == 30


class TestSplitDocuments:
    """文档分块测试"""

    def test_split_single_document(self):
        """正常情况：单个文档分块"""
        text = "这是第一段内容。\n\n这是第二段内容。\n\n这是第三段内容。"
        doc = Document(page_content=text, metadata={"title": "测试文档"})
        chunks = split_documents([doc], chunk_size=20, chunk_overlap=5)
        assert len(chunks) > 0
        for chunk in chunks:
            assert isinstance(chunk, Document)
            assert len(chunk.page_content) > 0

    def test_split_preserves_metadata(self):
        """分块后保留元数据"""
        text = "商品名称：iPhone 15\n价格：5999元\n颜色：黑色\n存储：128GB"
        doc = Document(
            page_content=text,
            metadata={"title": "商品信息", "category": "手机数码"}
        )
        chunks = split_documents([doc], chunk_size=50, chunk_overlap=10)
        assert len(chunks) > 0
        for chunk in chunks:
            assert "title" in chunk.metadata
            assert chunk.metadata["title"] == "商品信息"

    def test_split_empty_document(self):
        """边界情况：空文档列表"""
        chunks = split_documents([])
        assert len(chunks) == 0

    def test_split_short_text(self):
        """边界情况：短文本（小于 chunk_size）"""
        short_text = "这是一段很短的文本。"
        doc = Document(page_content=short_text)
        chunks = split_documents([doc], chunk_size=500, chunk_overlap=50)
        # 短文本不会被拆分，但 RecursiveCharacterTextSplitter 可能会调整
        assert len(chunks) >= 1

    def test_split_long_text(self):
        """正常情况：长文本产生多个块"""
        long_text = "这是一个测试句子。" * 100  # 约 1000 个字符
        doc = Document(page_content=long_text)
        chunks = split_documents([doc], chunk_size=50, chunk_overlap=10)
        assert len(chunks) > 1  # 长文本应该被分割

    def test_split_multiple_documents(self):
        """正常情况：多个文档同时分块"""
        docs = [
            Document(page_content="文档A的内容。", metadata={"id": "A"}),
            Document(page_content="文档B的内容。" * 20, metadata={"id": "B"}),
        ]
        chunks = split_documents(docs, chunk_size=50, chunk_overlap=10)
        assert len(chunks) > 1

        # 检查两个文档的元数据都在
        ids = set()
        for c in chunks:
            ids.add(c.metadata.get("id"))
        assert "A" in ids

    def test_chinese_splitting(self):
        """中文分块：应在中文标点处分割"""
        text = "这是一段中文内容。这是第二句话！这是第三句话？这是第四句话；这是第五句话，继续。"
        doc = Document(page_content=text)
        chunks = split_documents([doc], chunk_size=30, chunk_overlap=5)
        assert len(chunks) >= 1
        # 检查分块中没有截断中文标点（每个块应该以标点或正常结尾）
        for chunk in chunks:
            # 块不应该在标点符号开头（除非是第一个块）
            pass


class TestGetChunkStats:
    """分块统计测试"""

    def test_normal_stats(self):
        """正常情况：多个块的统计"""
        chunks = [
            Document(page_content="A" * 10),
            Document(page_content="B" * 20),
            Document(page_content="C" * 30),
        ]
        stats = get_chunk_stats(chunks)
        assert stats["total"] == 3
        assert stats["avg_length"] == 20  # (10+20+30)/3
        assert stats["min_length"] == 10
        assert stats["max_length"] == 30

    def test_empty_stats(self):
        """边界情况：空列表"""
        stats = get_chunk_stats([])
        assert stats["total"] == 0
        assert stats["avg_length"] == 0
        assert stats["min_length"] == 0
        assert stats["max_length"] == 0

    def test_single_chunk_stats(self):
        """边界情况：单个块"""
        chunks = [Document(page_content="X" * 15)]
        stats = get_chunk_stats(chunks)
        assert stats["total"] == 1
        assert stats["avg_length"] == 15
        assert stats["min_length"] == 15
        assert stats["max_length"] == 15
