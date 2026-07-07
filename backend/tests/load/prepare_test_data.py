"""
压测数据准备脚本
- 创建 100 个测试用户 (testuser001 ~ testuser100)
- 直接生成 JWT token（无需调 API）
- 每个用户预创建 1 个会话
- 输出到 test_users.json

用法：
  cd backend
  python tests/load/prepare_test_data.py
"""

import sys
import os
import json
import asyncio

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from app.core.database import async_session_factory, init_db
from app.core.security import hash_password, create_access_token
from app.models.user import User
from app.models.conversation import Conversation
from sqlalchemy import select

OUTPUT_FILE = os.path.join(os.path.dirname(__file__), "test_users.json")
NUM_USERS = 100
USER_PASSWORD = "test123456"


async def prepare():
    await init_db()

    async with async_session_factory() as db:
        # 检查是否已有测试用户
        result = await db.execute(
            select(User).where(User.username.like("testuser%"))
        )
        existing = result.scalars().all()

        if len(existing) >= NUM_USERS:
            print(f"[SKIP] 已有 {len(existing)} 个测试用户，跳过创建")
            users = existing[:NUM_USERS]
        else:
            # 批量创建测试用户
            print(f"创建 {NUM_USERS} 个测试用户...")
            users = []
            for i in range(1, NUM_USERS + 1):
                username = f"testuser{i:03d}"
                # 检查是否已存在
                r = await db.execute(select(User).where(User.username == username))
                u = r.scalar_one_or_none()
                if u is None:
                    u = User(
                        username=username,
                        email=f"{username}@test.com",
                        password_hash=hash_password(USER_PASSWORD),
                        is_admin=False,
                        is_active=True,
                    )
                    db.add(u)
                users.append(u)
            await db.commit()
            print(f"  创建完成: {NUM_USERS} 个用户")

        # 为每个用户生成 JWT token 和预创建会话
        print("生成 tokens 和会话...")
        test_data = []
        for u in users:
            # 直接生成 JWT token（sub 必须是字符串）
            token = create_access_token(data={"sub": str(u.id), "username": u.username})

            # 预创建会话
            r = await db.execute(
                select(Conversation).where(Conversation.user_id == u.id).limit(1)
            )
            conv = r.scalar_one_or_none()
            if conv is None:
                conv = Conversation(user_id=u.id, title="压力测试对话")
                db.add(conv)
                await db.commit()
                await db.refresh(conv)

            test_data.append({
                "username": u.username,
                "user_id": u.id,
                "password": USER_PASSWORD,
                "token": token,
                "conversation_id": conv.id,
            })

        await db.commit()

    # 写入 JSON 文件
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(test_data, f, ensure_ascii=False, indent=2)

    print(f"测试数据已保存到: {OUTPUT_FILE}")
    print(f"  共 {len(test_data)} 个用户")
    print(f"  密码统一: {USER_PASSWORD}")
    print(f"  每个用户各有 1 个预创建会话")


if __name__ == "__main__":
    asyncio.run(prepare())
