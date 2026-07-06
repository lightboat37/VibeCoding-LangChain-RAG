"""知识库管理服务"""

import os
from datetime import datetime
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc
from app.models.document import Document
from app.models.user import User
from app.schemas.knowledge_base import KBStats, DocumentListItem, PaginatedResponse
from app.utils.logger import logger


def _fmt(dt: datetime | None) -> str:
    """将 datetime 转为 UTC ISO 字符串（Z 后缀），浏览器自动转本地时间"""
    if dt is None:
        return ""
    if dt.tzinfo is None:
        return dt.isoformat() + "Z"
    return dt.isoformat()


class KBService:
    """知识库管理服务"""

    @staticmethod
    async def get_documents(
        db: AsyncSession,
        page: int = 1,
        page_size: int = 20,
        search: Optional[str] = None,
        status: Optional[str] = None,
    ) -> PaginatedResponse:
        """获取文档列表（分页 + 搜索 + 状态过滤）"""
        # 构建查询
        base_query = select(Document)
        count_query = select(func.count(Document.id))

        if search:
            like_expr = f"%{search}%"
            base_query = base_query.where(
                Document.title.ilike(like_expr) | Document.file_name.ilike(like_expr)
            )
            count_query = count_query.where(
                Document.title.ilike(like_expr) | Document.file_name.ilike(like_expr)
            )

        if status:
            base_query = base_query.where(Document.status == status)
            count_query = count_query.where(Document.status == status)

        # 总数
        count_result = await db.execute(count_query)
        total = count_result.scalar() or 0

        # 分页
        offset = (page - 1) * page_size
        base_query = base_query.order_by(desc(Document.created_at)).offset(offset).limit(page_size)
        result = await db.execute(base_query)
        documents = result.scalars().all()

        total_pages = max(1, (total + page_size - 1) // page_size)

        items = [
            DocumentListItem(
                id=d.id,
                title=d.title,
                description=d.description,
                file_name=d.file_name,
                file_type=d.file_type,
                file_size=d.file_size,
                chunk_count=d.chunk_count,
                status=d.status,
                error_message=d.error_message,
                uploaded_by=d.uploaded_by,
                created_at=_fmt(d.created_at),
                updated_at=_fmt(d.updated_at),
            )
            for d in documents
        ]

        return PaginatedResponse(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )

    @staticmethod
    async def get_document_by_id(db: AsyncSession, document_id: int) -> Optional[Document]:
        """根据 ID 获取文档"""
        result = await db.execute(select(Document).where(Document.id == document_id))
        return result.scalar_one_or_none()

    @staticmethod
    async def create_document(
        db: AsyncSession,
        user: User,
        file_name: str,
        file_path: str,
        file_type: str,
        file_size: int,
        title: str = "",
    ) -> Document:
        """创建文档记录"""
        doc = Document(
            title=title or file_name,
            file_name=file_name,
            file_type=file_type,
            file_size=file_size,
            status="uploading",
            uploaded_by=user.id,
        )
        db.add(doc)
        await db.flush()
        await db.refresh(doc)
        logger.info(f"文档记录已创建: {doc.id} - {file_name}")
        return doc

    @staticmethod
    async def update_document_status(
        db: AsyncSession,
        document_id: int,
        status: str,
        chunk_count: int = 0,
        error_message: Optional[str] = None,
    ) -> None:
        """更新文档处理状态"""
        result = await db.execute(select(Document).where(Document.id == document_id))
        doc = result.scalar_one_or_none()
        if doc:
            doc.status = status
            if chunk_count > 0:
                doc.chunk_count = chunk_count
            if error_message:
                doc.error_message = error_message
            await db.flush()

    @staticmethod
    async def delete_document(db: AsyncSession, document_id: int) -> Optional[Document]:
        """删除文档记录"""
        result = await db.execute(select(Document).where(Document.id == document_id))
        doc = result.scalar_one_or_none()
        if doc:
            # 删除物理文件
            file_path = os.path.join("data/uploads", doc.file_name)
            if os.path.exists(file_path):
                try:
                    os.remove(file_path)
                except OSError:
                    pass

            await db.delete(doc)
            await db.flush()
            logger.info(f"文档已删除: {document_id} - {doc.file_name}")
        return doc

    @staticmethod
    async def get_stats(db: AsyncSession) -> KBStats:
        """获取知识库统计"""
        # 总数
        total_result = await db.execute(select(func.count(Document.id)))
        total = total_result.scalar() or 0

        # 按状态统计
        status_result = await db.execute(
            select(Document.status, func.count(Document.id)).group_by(Document.status)
        )
        status_counts = dict(status_result.all())

        # 总 chunk 数
        chunk_result = await db.execute(select(func.sum(Document.chunk_count)))
        total_chunks = chunk_result.scalar() or 0

        return KBStats(
            total_documents=total,
            completed_documents=status_counts.get("completed", 0),
            processing_documents=status_counts.get("processing", 0),
            failed_documents=status_counts.get("failed", 0),
            total_chunks=total_chunks,
        )
