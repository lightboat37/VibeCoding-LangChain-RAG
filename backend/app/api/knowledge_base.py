"""知识库管理 API 路由 - 仅管理员可访问"""

import os
import uuid
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.deps import get_admin_user
from app.models.user import User
from app.models.document import Document
from app.schemas.knowledge_base import (
    DocumentListItem,
    DocumentStatusResponse,
    KBStats,
    PaginatedResponse,
)
from app.schemas.auth import MessageResponse
from app.services.kb_service import KBService
from app.rag.ingestion import process_document
from config import settings
from app.utils.logger import logger

router = APIRouter(prefix="/api/kb", tags=["知识库管理"])

ALLOWED_EXTENSIONS = {"pdf", "docx", "txt", "md", "csv", "xlsx"}


def allowed_file(filename: str) -> bool:
    """检查文件类型是否允许"""
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    return ext in ALLOWED_EXTENSIONS


@router.get("/documents", response_model=PaginatedResponse)
async def list_documents(
    page: int = 1,
    page_size: int = 20,
    search: str = "",
    status: str = "",
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """文档列表 - 分页+搜索"""
    return await KBService.get_documents(
        db,
        page=page,
        page_size=page_size,
        search=search or None,
        status=status or None,
    )


@router.post("/documents/upload", response_model=DocumentListItem)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    title: str = Form(""),
    description: str = Form(""),
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """上传文档 - 异步后台处理"""
    if not file.filename:
        raise HTTPException(status_code=400, detail="未选择文件")

    if not allowed_file(file.filename):
        raise HTTPException(status_code=400, detail=f"不支持的文件类型，允许: {', '.join(ALLOWED_EXTENSIONS)}")

    # 检查文件大小
    content = await file.read()
    file_size = len(content)
    max_size = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if file_size > max_size:
        raise HTTPException(status_code=400, detail=f"文件大小超过限制 ({settings.MAX_UPLOAD_SIZE_MB}MB)")

    # 保存文件
    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    saved_name = f"{uuid.uuid4().hex}.{ext}"
    upload_dir = settings.UPLOAD_DIR
    os.makedirs(upload_dir, exist_ok=True)
    saved_path = os.path.join(upload_dir, saved_name)

    with open(saved_path, "wb") as f:
        f.write(content)

    # 重置文件指针（以备后用）
    await file.seek(0)

    # 创建文档记录
    doc = await KBService.create_document(
        db,
        current_user,
        file_name=file.filename,
        file_path=saved_path,
        file_type=ext,
        file_size=file_size,
        title=title or file.filename,
    )

    # 异步处理文档
    background_tasks.add_task(
        process_document_in_background,
        doc_id=doc.id,
        file_path=saved_path,
        file_type=ext,
    )

    await db.commit()

    return DocumentListItem(
        id=doc.id,
        title=doc.title,
        description=doc.description,
        file_name=doc.file_name,
        file_type=doc.file_type,
        file_size=doc.file_size,
        chunk_count=doc.chunk_count,
        status=doc.status,
        error_message=doc.error_message,
        uploaded_by=doc.uploaded_by,
        created_at=doc.created_at.isoformat() + 'Z' if doc.created_at else '',
        updated_at=doc.updated_at.isoformat() + 'Z' if doc.updated_at else '',
    )


async def process_document_in_background(doc_id: int, file_path: str, file_type: str):
    """后台异步处理文档"""
    from app.core.database import async_session_factory
    from app.services.kb_service import KBService

    async with async_session_factory() as db:
        try:
            await KBService.update_document_status(db, doc_id, "processing")
            await db.commit()

            # 调用 RAG 摄入管道
            chunk_count = await process_document(doc_id, file_path, file_type)

            await KBService.update_document_status(db, doc_id, "completed", chunk_count=chunk_count)
            await db.commit()
            logger.info(f"文档处理完成: doc_id={doc_id}, chunks={chunk_count}")

        except Exception as e:
            logger.error(f"文档处理失败: doc_id={doc_id}, error={e}")
            try:
                await KBService.update_document_status(db, doc_id, "failed", error_message=str(e))
                await db.commit()
            except Exception:
                pass


@router.get("/documents/{document_id}", response_model=DocumentListItem)
async def get_document(
    document_id: int,
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """获取文档详情"""
    doc = await KBService.get_document_by_id(db, document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="文档不存在")

    return DocumentListItem(
        id=doc.id,
        title=doc.title,
        description=doc.description,
        file_name=doc.file_name,
        file_type=doc.file_type,
        file_size=doc.file_size,
        chunk_count=doc.chunk_count,
        status=doc.status,
        error_message=doc.error_message,
        uploaded_by=doc.uploaded_by,
        created_at=doc.created_at.isoformat() + 'Z' if doc.created_at else '',
        updated_at=doc.updated_at.isoformat() + 'Z' if doc.updated_at else '',
    )


@router.get("/documents/{document_id}/status", response_model=DocumentStatusResponse)
async def get_document_status(
    document_id: int,
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """查询文档处理状态"""
    doc = await KBService.get_document_by_id(db, document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="文档不存在")

    return DocumentStatusResponse(
        id=doc.id,
        status=doc.status,
        chunk_count=doc.chunk_count,
        error_message=doc.error_message,
    )


@router.delete("/documents/{document_id}", response_model=MessageResponse)
async def delete_document(
    document_id: int,
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """删除文档（含向量数据）"""
    doc = await KBService.delete_document(db, document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="文档不存在")

    # 同时删除 ChromaDB 中的向量
    try:
        from app.rag.vector_store import delete_document_vectors
        await delete_document_vectors(doc.id)
    except Exception as e:
        logger.warning(f"删除向量数据失败: {e}")

    return MessageResponse(message="文档已删除")


@router.post("/documents/{document_id}/reprocess", response_model=MessageResponse)
async def reprocess_document(
    document_id: int,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """重新处理文档"""
    doc = await KBService.get_document_by_id(db, document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="文档不存在")

    file_path = os.path.join(settings.UPLOAD_DIR, f"{uuid.uuid4().hex}.{doc.file_type}")
    # 查找原始文件
    import glob
    existing = glob.glob(os.path.join(settings.UPLOAD_DIR, f"*.{doc.file_type}"))
    if not existing:
        raise HTTPException(status_code=404, detail="原始文件不存在")

    # 删除旧向量
    try:
        from app.rag.vector_store import delete_document_vectors
        await delete_document_vectors(doc.id)
    except Exception:
        pass

    doc.status = "processing"
    doc.chunk_count = 0
    await db.flush()

    background_tasks.add_task(
        process_document_in_background,
        doc_id=doc.id,
        file_path=existing[0],
        file_type=doc.file_type,
    )

    return MessageResponse(message="文档正在重新处理")


@router.get("/stats", response_model=KBStats)
async def get_kb_stats(
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """获取知识库统计信息"""
    return await KBService.get_stats(db)
