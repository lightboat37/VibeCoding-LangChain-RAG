"""聊天服务 - RAG 问答核心流程（MySQL 优化版）

优化：DB 操作与 SSE 流式分离，避免长时间占用连接池
- 流式前：短事务验证会话 + 保存用户消息 + 取历史 → 立即提交
- 流式中：仅 RAG 检索 + LLM 生成（不占用 DB 连接）
- 流式后：短事务保存 AI 回复 + 更新标题 → 立即提交
"""

import json
import asyncio
from typing import AsyncGenerator, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from dashscope import Generation
from config import settings
from app.core.database import async_session_factory
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.user import User
from app.rag.retrieval import retrieve_relevant_chunks
from app.rag.generation import generate_answer_stream
from app.utils.logger import logger


async def _generate_title(user_question: str, ai_answer: str) -> str | None:
    """用轻量 LLM 生成 15 字以内的对话标题"""
    prompt = f"""根据以下对话内容，生成一个15字以内的简短标题，直接输出标题不要加任何前缀或说明。

用户问题：{user_question[:100]}
AI回答：{ai_answer[:200]}

标题："""

    try:
        response = Generation.call(
            model="qwen-turbo",
            prompt=prompt,
            api_key=settings.DASHSCOPE_API_KEY,
            result_format="message",
            max_tokens=30,
            temperature=0.3,
        )
        if response.status_code == 200:
            title = response.output.choices[0].message.content.strip()
            title = title.strip('"\'').strip()
            if 2 <= len(title) <= 30:
                return title
        return None
    except Exception:
        return None


class ChatService:
    """RAG 问答服务（优化版）"""

    @staticmethod
    async def process_chat(
        db: AsyncSession,
        user: User,
        conversation_id: int,
        user_message: str,
    ) -> AsyncGenerator[str, None]:
        """处理 RAG 问答 - SSE 流式返回"""

        # ====== 阶段 1：Pre-Stream（短事务，立即提交） ======
        # 验证会话归属
        result = await db.execute(
            select(Conversation).where(
                Conversation.id == conversation_id,
                Conversation.user_id == user.id,
            )
        )
        conv = result.scalar_one_or_none()
        if not conv:
            yield f"data: {json.dumps({'error': '会话不存在'})}\n\n"
            return

        need_title = (conv.title == "新对话")

        # 保存用户消息
        user_msg = Message(conversation_id=conversation_id, role="user", content=user_message)
        db.add(user_msg)
        await db.flush()  # 生成 ID，使后续查询可见

        # 获取对话历史（最近 20 条，包含刚插入的用户消息）
        history_result = await db.execute(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at)
            .limit(20)
        )
        history = list(history_result.scalars().all())

        # 构建历史文本
        chat_history = []
        for msg in history:
            role_label = "用户" if msg.role == "user" else "助手"
            chat_history.append(f"{role_label}: {msg.content}")
        history_text = "\n".join(chat_history)

        # 立即提交，释放连接
        await db.commit()
        logger.debug(f"Pre-stream 已提交, conv_id={conversation_id}")

        # ====== 阶段 2：Stream（无 DB 操作） ======
        logger.info(f"开始检索: {user_message[:50]}...")
        retrieved_docs = await retrieve_relevant_chunks(user_message, history_text)

        # 构建引用来源
        sources = []
        for doc in retrieved_docs:
            sources.append({
                "doc_title": doc.metadata.get("title", "未知文档"),
                "chunk_text": doc.page_content[:200],
                "score": round(float(doc.metadata.get("score", 0)), 4),
            })

        # 流式生成（不占用 DB 连接）
        full_answer = ""
        async for token in generate_answer_stream(user_message, retrieved_docs, history_text):
            full_answer += token
            yield f"data: {json.dumps({'token': token})}\n\n"

        # ====== 阶段 3：Post-Stream（新短事务保存结果） ======
        new_title = None
        if need_title:
            try:
                new_title = await _generate_title(user_message, full_answer)
            except Exception as e:
                logger.warning(f"标题生成失败: {e}")

        # 重试保存（处理连接池瞬时耗尽）
        saved = False
        for save_attempt in range(2):
            try:
                async with async_session_factory() as post_db:
                    ai_msg = Message(
                        conversation_id=conversation_id,
                        role="assistant",
                        content=full_answer,
                        sources=json.dumps(sources, ensure_ascii=False),
                        token_count=len(full_answer),
                    )
                    post_db.add(ai_msg)

                    if new_title:
                        result = await post_db.execute(
                            select(Conversation).where(Conversation.id == conversation_id)
                        )
                        c = result.scalar_one_or_none()
                        if c:
                            c.title = new_title

                    await post_db.commit()
                    logger.info(f"问答完成: conversation={conversation_id}, 检索到{len(sources)}条引用")
                    saved = True
                    break
            except Exception as e:
                if save_attempt == 0:
                    await asyncio.sleep(0.5)  # 等半秒重试
                else:
                    logger.error(f"Post-stream 保存失败: {e}")

        # 发送完成信号
        yield f"data: {json.dumps({'sources': sources})}\n\n"
        yield f"data: {json.dumps({'done': True, 'conversation_id': conversation_id, 'title': new_title or conv.title})}\n\n"

    @staticmethod
    async def regenerate_last_answer(
        db: AsyncSession,
        user: User,
        conversation_id: int,
    ) -> AsyncGenerator[str, None]:
        """重新生成最后一条回答"""
        # 验证会话归属
        result = await db.execute(
            select(Conversation).where(
                Conversation.id == conversation_id,
                Conversation.user_id == user.id,
            )
        )
        conv = result.scalar_one_or_none()
        if not conv:
            yield f"data: {json.dumps({'error': '会话不存在'})}\n\n"
            return

        # 获取最后一条用户消息
        last_user_result = await db.execute(
            select(Message)
            .where(
                Message.conversation_id == conversation_id,
                Message.role == "user",
            )
            .order_by(Message.created_at.desc())
            .limit(1)
        )
        last_user = last_user_result.scalar_one_or_none()
        if not last_user:
            yield f"data: {json.dumps({'error': '没有可重新生成的消息'})}\n\n"
            return

        # 删除最后的 AI 回答
        last_ai_result = await db.execute(
            select(Message)
            .where(
                Message.conversation_id == conversation_id,
                Message.role == "assistant",
            )
            .order_by(Message.created_at.desc())
            .limit(1)
        )
        last_ai = last_ai_result.scalar_one_or_none()
        if last_ai:
            await db.delete(last_ai)

        need_title = (conv.title == "新对话")

        # 获取历史（不包含已删除的 AI 回复）
        history_result = await db.execute(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at)
            .limit(20)
        )
        history = list(history_result.scalars().all())

        chat_history = []
        for msg in history:
            role_label = "用户" if msg.role == "user" else "助手"
            chat_history.append(f"{role_label}: {msg.content}")
        history_text = "\n".join(chat_history)

        await db.commit()

        # Stream（无 DB）
        retrieved_docs = await retrieve_relevant_chunks(last_user.content, history_text)
        sources = []
        for doc in retrieved_docs:
            sources.append({
                "doc_title": doc.metadata.get("title", "未知文档"),
                "chunk_text": doc.page_content[:200],
                "score": round(float(doc.metadata.get("score", 0)), 4),
            })

        full_answer = ""
        async for token in generate_answer_stream(last_user.content, retrieved_docs, history_text):
            full_answer += token
            yield f"data: {json.dumps({'token': token})}\n\n"

        # Post-stream 保存
        new_title = None
        if need_title:
            try:
                new_title = await _generate_title(last_user.content, full_answer)
            except Exception as e:
                logger.warning(f"标题生成失败: {e}")

        async with async_session_factory() as post_db:
            try:
                ai_msg = Message(
                    conversation_id=conversation_id,
                    role="assistant",
                    content=full_answer,
                    sources=json.dumps(sources, ensure_ascii=False),
                    token_count=len(full_answer),
                )
                post_db.add(ai_msg)
                if new_title:
                    r = await post_db.execute(
                        select(Conversation).where(Conversation.id == conversation_id)
                    )
                    c = r.scalar_one_or_none()
                    if c:
                        c.title = new_title
                await post_db.commit()
            except Exception as e:
                await post_db.rollback()
                logger.error(f"Post-stream 保存失败: {e}")

        yield f"data: {json.dumps({'sources': sources})}\n\n"
        yield f"data: {json.dumps({'done': True})}\n\n"
