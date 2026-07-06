"""文档摄入管道 - 上传 → 解析 → 分块 → 向量化 → 存储"""

import os
from typing import List
from langchain_core.documents import Document
from langchain_community.document_loaders import (
    PyMuPDFLoader,
    Docx2txtLoader,
    TextLoader,
    CSVLoader,
)
from app.rag.chunker import split_documents
from app.rag.embeddings import embeddings
from app.rag.vector_store import add_documents_to_store
from app.utils.logger import logger


def _load_xlsx(file_path: str) -> List[Document]:
    """使用 openpyxl 加载 Excel 文件"""
    import openpyxl
    wb = openpyxl.load_workbook(file_path, read_only=True)
    documents = []
    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        rows = []
        for row in ws.iter_rows(values_only=True):
            row_text = "\t".join([str(cell) if cell is not None else "" for cell in row])
            if row_text.strip():
                rows.append(row_text)
        if rows:
            text = f"[Sheet: {sheet_name}]\n" + "\n".join(rows)
            documents.append(Document(page_content=text, metadata={"sheet": sheet_name}))
    wb.close()
    return documents


def load_document(file_path: str, file_type: str) -> List[Document]:
    """
    根据文件类型加载文档
    支持: PDF, DOCX, TXT, MD, CSV, XLSX
    """
    file_type = file_type.lower().strip(".")

    if file_type == "xlsx":
        logger.info(f"开始解析 Excel: {file_path}")
        documents = _load_xlsx(file_path)
    elif file_type in ("txt", "md"):
        logger.info(f"开始解析文本: {file_path}")
        loader = TextLoader(file_path, encoding="utf-8")
        documents = loader.load()
    elif file_type == "csv":
        logger.info(f"开始解析 CSV: {file_path}")
        loader = CSVLoader(file_path, encoding="utf-8")
        documents = loader.load()
    elif file_type == "pdf":
        logger.info(f"开始解析 PDF: {file_path}")
        loader = PyMuPDFLoader(file_path)
        documents = loader.load()
    elif file_type == "docx":
        logger.info(f"开始解析 Word: {file_path}")
        loader = Docx2txtLoader(file_path)
        documents = loader.load()
    else:
        raise ValueError(f"不支持的文档类型: {file_type}")

    # 丰富元数据
    file_name = os.path.basename(file_path)
    for doc in documents:
        doc.metadata["source_file"] = file_name
        doc.metadata["title"] = file_name

    logger.info(f"文档解析完成: {len(documents)} 页/段")
    return documents


async def process_document(doc_id: int, file_path: str, file_type: str) -> int:
    """
    完整文档摄入流程:
    1. 加载解析文档
    2. 智能分块
    3. 批量向量化
    4. 存入 ChromaDB
    """
    # 1. 加载文档
    documents = load_document(file_path, file_type)

    if not documents:
        raise ValueError("文档内容为空")

    # 2. 分块
    chunks = split_documents(documents)

    # 为每个 chunk 添加文档 ID 元数据
    for chunk in chunks:
        chunk.metadata["doc_id"] = doc_id

    logger.info(f"文档分块完成: doc_id={doc_id}, chunks={len(chunks)}")

    # 3. 批量向量化
    texts = [chunk.page_content for chunk in chunks]
    logger.info(f"开始向量化: {len(texts)} 条文本...")

    # 分批处理（每批 20 条，避免 API 速率限制）
    batch_size = 20
    all_embeddings = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i:i + batch_size]
        batch_embeddings = await embeddings.aembed_documents(batch)
        all_embeddings.extend(batch_embeddings)
        logger.debug(f"向量化进度: {min(i + batch_size, len(texts))}/{len(texts)}")

    # 4. 存入向量库
    stored_count = await add_documents_to_store(doc_id, chunks, all_embeddings)
    logger.info(f"文档摄入完成: doc_id={doc_id}, 共 {stored_count} 个向量块")

    return stored_count
