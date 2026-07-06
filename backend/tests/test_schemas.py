"""测试 app.schemas — Pydantic 数据校验"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from datetime import datetime
from app.schemas.auth import UserRegister, UserLogin, ChangePassword, UserInfo, TokenResponse
from app.schemas.chat import ChatRequest, SourceInfo
from app.schemas.knowledge_base import KBStats


class TestUserRegister:
    """用户注册校验"""

    def test_valid_registration(self):
        """正常情况：合法的注册数据"""
        data = UserRegister(username="testuser", password="abc123", email="test@example.com")
        assert data.username == "testuser"
        assert data.password == "abc123"

    def test_short_username(self):
        """边界情况：用户名过短"""
        with pytest.raises(Exception):
            UserRegister(username="a", password="123456")

    def test_short_password(self):
        """边界情况：密码过短"""
        with pytest.raises(Exception):
            UserRegister(username="validuser", password="12345")  # 需要至少6位

    def test_minimum_valid(self):
        """边界情况：最小合法值"""
        data = UserRegister(username="ab", password="123456")  # 刚好2字符 + 6位密码
        assert data.username == "ab"

    def test_missing_email(self):
        """边界情况：邮箱可选"""
        data = UserRegister(username="testuser", password="123456")
        assert data.email is None

    def test_empty_username(self):
        """异常情况：空用户名"""
        with pytest.raises(Exception):
            UserRegister(username="", password="123456")


class TestUserLogin:
    """用户登录校验"""

    def test_valid_login(self):
        data = UserLogin(username="admin", password="123456")
        assert data.username == "admin"

    def test_empty_credentials(self):
        """边界情况：空凭证应允许创建（实际校验在 API 层）"""
        data = UserLogin(username="", password="")
        assert data.username == ""

    def test_missing_fields(self):
        with pytest.raises(Exception):
            UserLogin(username="admin")  # 缺少 password


class TestChangePassword:
    """修改密码校验"""

    def test_valid_change(self):
        data = ChangePassword(old_password="old123", new_password="new456")
        assert data.old_password == "old123"
        assert data.new_password == "new456"

    def test_short_new_password(self):
        with pytest.raises(Exception):
            ChangePassword(old_password="old123", new_password="12345")  # < 6


class TestUserInfo:
    """UserInfo 序列化测试"""

    def test_valid_user_info(self):
        info = UserInfo(
            id=1,
            username="admin",
            email="admin@test.com",
            is_admin=True,
            is_active=True,
            created_at="2026-07-05T14:00:00",
        )
        assert info.id == 1
        assert info.is_admin is True
        assert info.created_at == "2026-07-05T14:00:00"

    def test_minimal_user_info(self):
        """最小字段"""
        info = UserInfo(
            id=2,
            username="user",
            email=None,
            is_admin=False,
            is_active=True,
            created_at="2026-01-01T00:00:00",
        )
        assert info.email is None
        assert info.is_admin is False


class TestChatRequest:
    """聊天请求校验"""

    def test_valid_chat(self):
        req = ChatRequest(message="这款产品有什么特点？")
        assert "产品" in req.message

    def test_empty_message(self):
        with pytest.raises(Exception):
            ChatRequest(message="")

    def test_long_message(self):
        long_msg = "请问" * 500
        req = ChatRequest(message=long_msg)
        assert len(req.message) > 0


class TestKBStats:
    """知识库统计"""

    def test_stats_creation(self):
        stats = KBStats(
            total_documents=10,
            completed_documents=8,
            processing_documents=1,
            failed_documents=1,
            total_chunks=256,
        )
        assert stats.total_documents == 10
        assert stats.failed_documents == 1
        assert stats.total_chunks == 256

    def test_zero_stats(self):
        stats = KBStats(
            total_documents=0,
            completed_documents=0,
            processing_documents=0,
            failed_documents=0,
            total_chunks=0,
        )
        assert stats.total_documents == 0
