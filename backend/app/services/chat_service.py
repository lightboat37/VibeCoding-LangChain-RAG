"""聊天服务 - RAG 问答核心流程"""

import json
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from dashscope import Generation
from config import settings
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
            # 清理可能的引号和多余字符
            title = title.strip('"\'').strip()
            if 2 <= len(title) <= 30:
                return title
        return None
    except Exception:
        return None


class ChatService:
    """RAG 问答服务"""

    @staticmethod
    async def process_chat(
        db: AsyncSession,
        user: User,
        conversation_id: int,
        user_message: str,
    ) -> AsyncGenerator[str, None]:
        """
        处理 RAG 问答 - SSE 流式返回
        流程：保存用户消息 → 检索知识库 → LLM 流式生成 → 保存AI回答 → 流式输出
        """
        # 1. 验证会话归属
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

        # 2. 保存用户消息
        user_msg = Message(conversation_id=conversation_id, role="user", content=user_message)
        db.add(user_msg)

        # 3. 获取对话历史（用于上下文）
        history_result = await db.execute(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at)
            .limit(20)  # 最近20条消息
        )
        history = list(history_result.scalars().all())
        history.append(user_msg)  # 加上当前用户消息

        # 4. 构建对话历史字符串
        chat_history = []
        for msg in history:
            role_label = "用户" if msg.role == "user" else "助手"
            chat_history.append(f"{role_label}: {msg.content}")
        history_text = "\n".join(chat_history)

        # 5. 检索相关知识库片段
        logger.info(f"开始检索: {user_message[:50]}...")
        retrieved_docs = await retrieve_relevant_chunks(user_message, history_text)

        # 6. 构建引用来源列表
        sources = []
        for doc in retrieved_docs:
            sources.append({
                "doc_title": doc.metadata.get("title", "未知文档"),
                "chunk_text": doc.page_content[:200],
                "score": round(float(doc.metadata.get("score", 0)), 4),
            })

        # 7. 流式生成回答，边生成边通过 SSE 推送
        full_answer = ""
        async for token in generate_answer_stream(user_message, retrieved_docs, history_text):
            full_answer += token
            yield f"data: {json.dumps({'token': token})}\n\n"

        # 8. 保存 AI 回答到数据库
        ai_msg = Message(
            conversation_id=conversation_id,
            role="assistant",
            content=full_answer,
            sources=json.dumps(sources, ensure_ascii=False),
            token_count=len(full_answer),
        )
        db.add(ai_msg)

        # 9. 首次对话后自动生成标题
        if conv.title == "新对话":
            try:
                new_title = await _generate_title(user_message, full_answer)
                if new_title:
                    conv.title = new_title
            except Exception as e:
                logger.warning(f"标题生成失败: {e}")

        # 10. 发送引用来源和完成信号
        yield f"data: {json.dumps({'sources': sources})}\n\n"
        yield f"data: {json.dumps({'done': True, 'conversation_id': conversation_id, 'title': conv.title})}\n\n"

        logger.info(f"问答完成: conversation={conversation_id}, 检索到{len(sources)}条引用")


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

        # 获取最后一条AI消息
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
        if last_ai:
            await db.delete(last_ai)

        # 获取历史
        history_result = await db.execute(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at)
            .limit(20)
        )
        history = list(history_result.scalars().all())

        chat_history = []
        for msg in history:
            if msg.id == (last_ai.id if last_ai else -1):
                continue
            role_label = "用户" if msg.role == "user" else "助手"
            chat_history.append(f"{role_label}: {msg.content}")
        history_text = "\n".join(chat_history)

        # 检索和生成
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

        ai_msg = Message(
            conversation_id=conversation_id,
            role="assistant",
            content=full_answer,
            sources=json.dumps(sources, ensure_ascii=False),
            token_count=len(full_answer),
        )
        db.add(ai_msg)

        # 标题生成
        if conv.title == "新对话":
            try:
                new_title = await _generate_title(last_user.content, full_answer)
                if new_title:
                    conv.title = new_title
            except Exception as e:
                logger.warning(f"标题生成失败: {e}")

        yield f"data: {json.dumps({'sources': sources})}\n\n"
        yield f"data: {json.dumps({'done': True})}\n\n"
