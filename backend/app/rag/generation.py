"""生成链 - 带引用溯源的 RAG 问答生成"""

from typing import List, AsyncGenerator
from dashscope import Generation
from langchain_core.documents import Document
from config import settings
from app.utils.logger import logger


RAG_PROMPT_TEMPLATE = """你是一个基于阿里云通义千问（qwen-plus）大模型的电商智能客服助手，专门为电商平台的用户解答商品相关问题。

## 你的身份
你的名字是"小睿"，由 LangChain + RAG 技术驱动，底层使用阿里云百炼平台的 qwen-plus 大语言模型。

## 回答规则
1. **商品相关问题**：严格基于下方知识库内容回答，引用具体信息（规格、价格、功能等）
2. **闲聊/自我介绍**：如果用户问"你是谁"、"你是什么模型"、"你好"等非商品问题，自然地介绍自己（你是小睿，基于 qwen-plus 大模型等），**不需要**引用知识库
3. **知识库无法回答的商品问题**：如实告知用户当前知识库中暂无相关信息，建议联系人工客服

## 知识库参考内容：
{context}

## 对话历史：
{history}

## 用户问题：
{question}

## 回答："""


async def generate_answer_stream(
    query: str,
    retrieved_docs: List[Document],
    history: str = "",
) -> AsyncGenerator[str, None]:
    """
    流式生成回答
    - 将检索到的知识库片段拼接为上下文
    - 使用 RAG Prompt 模板
    - 通过 SSE 流式输出
    """
    # 1. 构建知识库上下文
    context_parts = []
    for i, doc in enumerate(retrieved_docs):
        title = doc.metadata.get("title", "未知文档")
        context_parts.append(f"[文档{i+1}: {title}]\n{doc.page_content}")

    context = "\n\n---\n\n".join(context_parts) if context_parts else "暂无相关知识库内容"

    if not retrieved_docs:
        # 没有知识库内容时的备选提示
        system_hint = "（注意：当前知识库中没有找到与用户问题直接相关的内容，请如实告知用户。）"
    else:
        system_hint = ""

    # 2. 构建完整 Prompt
    prompt = RAG_PROMPT_TEMPLATE.format(
        context=context,
        history=history[-2000:] if history else "无历史对话",  # 限制历史长度
        question=query,
    )

    logger.info(f"LLM 生成中... (上下文: {len(context)} 字符, 引用: {len(retrieved_docs)} 个片段)")

    # 3. 调用百炼 LLM 流式生成
    try:
        response = Generation.call(
            model=settings.LLM_MODEL,
            prompt=prompt,
            api_key=settings.DASHSCOPE_API_KEY,
            result_format="message",
            stream=True,
            incremental_output=True,
            temperature=0.7,
            max_tokens=2000,
            top_p=0.9,
        )

        for event in response:
            if event.status_code == 200:
                message = event.output.choices[0].message
                content = message.content
                if content:
                    yield content
            else:
                logger.error(f"LLM 生成错误: {event.message}")
                yield f"\n\n[生成错误: {event.message}]"
                break

    except Exception as e:
        logger.error(f"LLM API 异常: {e}")
        yield f"\n\n[服务异常，请稍后重试: {str(e)}]"
