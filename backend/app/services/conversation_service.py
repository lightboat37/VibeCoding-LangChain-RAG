"""会话服务"""

from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.user import User
from app.schemas.conversation import (
    ConversationCreate,
    ConversationUpdate,
    ConversationDetail,
    ConversationListItem,
)


class ConversationService:
    """会话管理服务"""

    @staticmethod
    async def get_user_conversations(db: AsyncSession, user: User) -> list[ConversationListItem]:
        """获取用户的所有会话列表（带消息数量）"""
        query = (
            select(
                Conversation,
                func.count(Message.id).label("message_count"),
            )
            .outerjoin(Message, Message.conversation_id == Conversation.id)
            .where(Conversation.user_id == user.id)
            .group_by(Conversation.id)
            .order_by(desc(Conversation.updated_at))
        )
        result = await db.execute(query)
        rows = result.all()

        items = []
        for conv, msg_count in rows:
            item = ConversationListItem(
                id=conv.id,
                user_id=conv.user_id,
                title=conv.title,
                created_at=conv.created_at.isoformat() + 'Z' if conv.created_at else '',
                updated_at=conv.updated_at.isoformat() + 'Z' if conv.updated_at else '',
                message_count=msg_count,
            )
            items.append(item)
        return items

    @staticmethod
    async def create_conversation(db: AsyncSession, user: User, data: ConversationCreate) -> ConversationDetail:
        """创建新会话"""
        conv = Conversation(user_id=user.id, title=data.title)
        db.add(conv)
        await db.flush()
        await db.refresh(conv)

        return ConversationDetail(
            id=conv.id,
            user_id=conv.user_id,
            title=conv.title,
            created_at=conv.created_at.isoformat() + 'Z' if conv.created_at else '',
            updated_at=conv.updated_at.isoformat() + 'Z' if conv.updated_at else '',
            messages=[],
        )

    @staticmethod
    async def get_conversation_detail(db: AsyncSession, user: User, conversation_id: int) -> ConversationDetail:
        """获取会话详情（含所有消息）"""
        result = await db.execute(
            select(Conversation).where(
                Conversation.id == conversation_id,
                Conversation.user_id == user.id,
            )
        )
        conv = result.scalar_one_or_none()
        if not conv:
            raise ValueError("会话不存在")

        # 获取消息
        msg_result = await db.execute(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at)
        )
        messages = msg_result.scalars().all()

        from app.schemas.conversation import MessageSchema
        return ConversationDetail(
            id=conv.id,
            user_id=conv.user_id,
            title=conv.title,
            created_at=conv.created_at.isoformat() + 'Z' if conv.created_at else '',
            updated_at=conv.updated_at.isoformat() + 'Z' if conv.updated_at else '',
            messages=[
                MessageSchema(
                    id=m.id,
                    conversation_id=m.conversation_id,
                    role=m.role,
                    content=m.content,
                    sources=m.sources,
                    token_count=m.token_count,
                    created_at=m.created_at.isoformat() + 'Z' if m.created_at else '',
                )
                for m in messages
            ],
        )

    @staticmethod
    async def update_conversation(db: AsyncSession, user: User, conversation_id: int, data: ConversationUpdate) -> ConversationDetail:
        """更新会话标题"""
        result = await db.execute(
            select(Conversation).where(
                Conversation.id == conversation_id,
                Conversation.user_id == user.id,
            )
        )
        conv = result.scalar_one_or_none()
        if not conv:
            raise ValueError("会话不存在")

        conv.title = data.title
        await db.flush()
        await db.refresh(conv)

        return await ConversationService.get_conversation_detail(db, user, conv.id)

    @staticmethod
    async def delete_conversation(db: AsyncSession, user: User, conversation_id: int) -> None:
        """删除会话（级联删除消息）"""
        result = await db.execute(
            select(Conversation).where(
                Conversation.id == conversation_id,
                Conversation.user_id == user.id,
            )
        )
        conv = result.scalar_one_or_none()
        if not conv:
            raise ValueError("会话不存在")

        await db.delete(conv)
        await db.flush()
