"""认证服务"""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.user import User
from app.core.security import hash_password, verify_password, create_access_token
from app.schemas.auth import UserRegister, UserLogin, TokenResponse, UserInfo


def _user_to_info(user: User) -> UserInfo:
    """将 User ORM 模型转为 UserInfo"""
    return UserInfo(
        id=user.id,
        username=user.username,
        email=user.email,
        is_admin=user.is_admin,
        is_active=user.is_active,
        created_at=user.created_at.isoformat() if user.created_at else "",
    )


class AuthService:
    """用户认证服务"""

    @staticmethod
    async def register(db: AsyncSession, data: UserRegister) -> UserInfo:
        """用户注册"""
        result = await db.execute(select(User).where(User.username == data.username))
        if result.scalar_one_or_none():
            raise ValueError("用户名已存在")

        user = User(
            username=data.username,
            email=data.email,
            password_hash=hash_password(data.password),
            is_admin=False,
        )
        db.add(user)
        await db.flush()
        await db.refresh(user)

        return _user_to_info(user)

    @staticmethod
    async def login(db: AsyncSession, data: UserLogin) -> TokenResponse:
        """用户登录"""
        result = await db.execute(select(User).where(User.username == data.username))
        user = result.scalar_one_or_none()

        if not user:
            raise ValueError("用户名或密码错误")
        if not verify_password(data.password, user.password_hash):
            raise ValueError("用户名或密码错误")
        if not user.is_active:
            raise ValueError("账户已被禁用")

        access_token = create_access_token(data={"sub": str(user.id), "username": user.username})
        return TokenResponse(access_token=access_token)

    @staticmethod
    async def change_password(db: AsyncSession, user: User, old_password: str, new_password: str) -> None:
        """修改密码"""
        if not verify_password(old_password, user.password_hash):
            raise ValueError("旧密码不正确")

        user.password_hash = hash_password(new_password)
        await db.flush()

    @staticmethod
    async def get_user_info(user: User) -> UserInfo:
        """获取用户信息"""
        return _user_to_info(user)

