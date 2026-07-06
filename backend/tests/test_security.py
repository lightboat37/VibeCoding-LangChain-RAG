"""测试 app.core.security — JWT 令牌 + 密码哈希"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token,
)


class TestPasswordHashing:
    """密码哈希测试"""

    def test_hash_and_verify_normal(self):
        """正常情况：哈希后可以验证"""
        password = "my_secure_password_123"
        hashed = hash_password(password)
        assert hashed != password
        assert verify_password(password, hashed) is True

    def test_verify_wrong_password(self):
        """验证失败：错误密码"""
        hashed = hash_password("correct_password")
        assert verify_password("wrong_password", hashed) is False

    def test_hash_empty_password(self):
        """边界情况：空密码也应能哈希"""
        hashed = hash_password("")
        assert isinstance(hashed, str)
        assert len(hashed) > 0
        assert verify_password("", hashed) is True

    def test_hash_long_password(self):
        """边界情况：长密码（>72字节会被截断）"""
        long_pw = "a" * 100
        hashed = hash_password(long_pw)
        # bcrypt 自动截断到 72 字节，前 72 字节应能验证
        assert verify_password(long_pw[:72], hashed) is True

    def test_hash_different_salts(self):
        """每次哈希结果不同（随机 salt）"""
        pw = "same_password"
        h1 = hash_password(pw)
        h2 = hash_password(pw)
        assert h1 != h2  # 不同 salt 产生不同哈希
        assert verify_password(pw, h1) is True
        assert verify_password(pw, h2) is True

    def test_hash_special_characters(self):
        """特殊字符密码"""
        pw = "中文密码!@#$%^&*()_+-=[]{}|;':\",./<>?"
        hashed = hash_password(pw)
        assert verify_password(pw, hashed) is True


class TestJWTToken:
    """JWT 令牌测试"""

    def test_create_and_decode_normal(self):
        """正常情况：创建令牌并解码"""
        data = {"sub": "42", "username": "testuser"}
        token = create_access_token(data)
        assert isinstance(token, str)
        assert len(token) > 20

        decoded = decode_access_token(token)
        assert decoded is not None
        assert decoded["sub"] == "42"
        assert decoded["username"] == "testuser"
        assert "exp" in decoded

    def test_decode_invalid_token(self):
        """异常情况：无效令牌返回 None"""
        assert decode_access_token("invalid.token.here") is None
        assert decode_access_token("") is None
        assert decode_access_token("not.a.jwt") is None

    def test_decode_expired_token(self):
        """边界情况：过期令牌返回 None"""
        from datetime import timedelta
        # 创建一个已过期的令牌
        token = create_access_token({"sub": "1"}, expires_delta=timedelta(seconds=-1))
        decoded = decode_access_token(token)
        # 注意：极短时间差可能导致偶尔通过，这里只检查不是正常解码
        # jwt 库本身会校验过期时间
        assert decoded is None  # 过期的令牌解码失败

    def test_token_with_empty_data(self):
        """边界情况：空数据令牌"""
        token = create_access_token({})
        decoded = decode_access_token(token)
        assert decoded is not None
        assert "exp" in decoded

    def test_token_with_string_id(self):
        """正常情况：字符串用户 ID（实际使用场景）"""
        token = create_access_token({"sub": "12345", "role": "admin"})
        decoded = decode_access_token(token)
        assert decoded is not None
        assert decoded["sub"] == "12345"
        assert decoded["role"] == "admin"

    def test_token_has_bearer_format(self):
        """Token 格式可用作 Bearer"""
        token = create_access_token({"sub": "1"})
        # 验证 token 可以被 HTTP Authorization 头使用（无特殊字符）
        assert "\n" not in token
        assert "\r" not in token
        assert " " not in token  # JWT 不应包含空格
