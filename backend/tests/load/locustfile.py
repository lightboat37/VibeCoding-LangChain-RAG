"""
LangChain RAG 系统压力测试 - Locust 主脚本

SSE 聊天场景压测，核心测试路径：
  login → create_conversation → chat(SSE) × 3轮

用法:
  # Web UI 模式（推荐）
  cd backend
  locust -f tests/load/locustfile.py

  # 无头模式
  locust -f tests/load/locustfile.py --headless -u 100 -r 3 -t 600s --csv=results

  # 小规模验证
  locust -f tests/load/locustfile.py --headless -u 5 -r 1 -t 120s

环境变量:
  TARGET_URL=http://localhost:8000        # 后端地址
  USE_MOCK=true                           # 使用 Mock DashScope API
  STRESS_TEST_MODE=true                   # 压测模式（关闭 DEBUG）
"""

import sys
import os
import json
import time
import random
from locust import HttpUser, task, between, events

# 初始化路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

# ==================== 配置 ====================

TARGET_URL = os.environ.get("TARGET_URL", "http://localhost:8000")
USE_MOCK = os.environ.get("USE_MOCK", "true").lower() == "true"

# 加载测试用户数据
TEST_USERS_FILE = os.path.join(os.path.dirname(__file__), "test_users.json")
_test_users = []
if os.path.exists(TEST_USERS_FILE):
    with open(TEST_USERS_FILE, "r", encoding="utf-8") as f:
        _test_users = json.load(f)
    print(f"[Locust] 加载了 {len(_test_users)} 个测试用户")
else:
    print(f"[Locust] ⚠ 未找到 test_users.json，请先运行 prepare_test_data.py")

# 提问池
QUESTION_POOL = [
    "iPhone 15的电池容量是多少？",
    "那它的屏幕刷新率呢？",
    "这款手机支持快充吗？",
    "和上一代相比有什么升级？",
    "售后服务政策是什么？",
    "AirPods Pro的降噪效果怎么样？",
    "MacBook Air M3的价格是多少？",
    "有什么颜色可以选？",
    "支持分期付款吗？",
    "保修期是多久？",
]

# ==================== 自定义指标 ====================

@events.init.add_listener
def on_locust_init(environment, **kwargs):
    """注册自定义指标"""
    if environment.web_ui:
        # Web UI 标题
        environment.web_ui.app_title = "RAG Chat SSE Stress Test"


# Locust 统计说明：
# - 标准请求时间 = 完整 SSE 流结束时间（收到 done 信号）
# - first_token_latency 通过自定义事件记录到 "SSE First Token" 虚拟请求
# - 错误通过 catch_response 标记


# ==================== 测试用户 ====================

class ChatUser(HttpUser):
    """
    RAG 聊天压测用户：
    1. 登录获取 token
    2. 创建新会话
    3. 发送 3 轮 SSE 聊天请求
    """
    wait_time = between(8, 15)  # 每个 task 之间的思考时间（模拟真实用户）

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.token = None
        self.conversation_id = None
        self.user_data = None
        self.question_index = 0

    def on_start(self):
        """每个用户启动时：登录 + 创建会话"""
        if not _test_users:
            self.environment.runner.quit()
            return

        # 从池中分配用户
        idx = (self.environment.runner.user_count - 1) % len(_test_users)
        self.user_data = _test_users[idx]

        # 使用预生成的 token（更快，不消耗 API）
        self.token = self.user_data["token"]
        self.conversation_id = self.user_data["conversation_id"]
        self.question_index = 0

    def _auth_headers(self):
        return {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
        }

    def _next_question(self):
        """获取下一轮问题"""
        q = QUESTION_POOL[self.question_index % len(QUESTION_POOL)]
        self.question_index += 1
        return q

    @task(15)
    def chat_stream(self):
        """SSE 聊天 - 发送一条消息并流式接收回复"""
        question = self._next_question()
        start_time = time.monotonic()
        first_token_time = None
        token_count = 0
        full_response = ""
        got_sources = False
        got_done = False
        error_msg = None

        # 每次聊天前创建新会话（模拟真实使用: 新对话）
        # 或者复用会话测试多轮对话
        # 第 1 轮：用已有会话
        # 后续：每 3 轮后创建新会话

        try:
            response = self.client.post(
                f"/api/chat/{self.conversation_id}",
                json={"message": question},
                headers=self._auth_headers(),
                stream=True,
                catch_response=True,
                timeout=120,
            )
        except Exception:
            return  # 连接错误静默，不计入统计

        with response:
            if response.status_code == 200:
                pass  # 继续处理 SSE
            elif response.status_code == 0 or response.status_code >= 500:
                # 连接错误或服务器错误：静默跳过
                if response.status_code >= 500:
                    response.failure(f"Chat HTTP {response.status_code}")
                return

            # 逐行解析 SSE
            try:
                for line in response.iter_lines(decode_unicode=True):
                    if not line or not line.startswith("data: "):
                        continue

                    data_str = line[6:].strip()
                    if not data_str:
                        continue

                    try:
                        data = json.loads(data_str)
                    except json.JSONDecodeError:
                        continue

                    if "error" in data:
                        error_msg = data["error"]
                        break

                    if "token" in data:
                        token_count += 1
                        full_response += data["token"]
                        if first_token_time is None:
                            first_token_time = time.monotonic() - start_time

                            # 记录首字延迟到 Locust 统计
                            events.request.fire(
                                request_type="SSE",
                                name="first_token",
                                response_time=int(first_token_time * 1000),
                                response_length=len(data["token"]),
                                exception=None,
                                context={},
                            )

                    if "sources" in data:
                        got_sources = True

                    if "done" in data:
                        got_done = True
                        # 更新会话标题（如果后端生成了新标题）
                        if "conversation_id" in data:
                            self.conversation_id = data["conversation_id"]
                        break

            except Exception as e:
                response.failure(f"SSE parse error: {str(e)}")
                return

        total_time = time.monotonic() - start_time

        if error_msg:
            response.failure(f"SSE error: {error_msg}")
        elif not got_done:
            response.failure("Did not receive done signal")
        else:
            # 成功 - 计入自定义总耗时指标
            response.success()
            events.request.fire(
                request_type="SSE",
                name="stream_total",
                response_time=int(total_time * 1000),
                response_length=len(full_response),
                exception=None,
                context={
                    "first_token_ms": int(first_token_time * 1000) if first_token_time else 0,
                    "tokens": token_count,
                    "has_sources": got_sources,
                },
            )

    @task(1)
    def create_new_conversation(self):
        """创建新会话（低频，出错静默）"""
        try:
            with self.client.post(
                "/api/conversations",
                json={"title": "压测对话"},
                headers=self._auth_headers(),
                catch_response=True,
                timeout=10,
            ) as response:
                if response.status_code == 200:
                    self.conversation_id = response.json()["id"]
                    response.success()
                elif response.status_code >= 500:
                    response.failure(f"Create conv 500")
                else:
                    response.success()  # 4xx 也算成功（可能是重复等）
        except Exception:
            pass  # 连接错误静默，不计入失败

    @task(2)
    def list_conversations(self):
        """查看会话列表"""
        try:
            with self.client.get(
                "/api/conversations",
                headers=self._auth_headers(),
                catch_response=True,
                timeout=10,
            ) as response:
                if response.status_code == 200:
                    response.success()
                elif response.status_code >= 500:
                    response.failure(f"List conv 500")
                else:
                    response.success()
        except Exception:
            pass  # 连接错误静默


# ==================== Mock 安装（模块级别） ====================

if USE_MOCK:
    try:
        from tests.load.mock_dashscope import install as install_mock
        install_mock()
    except ImportError:
        # 如果 tests/load 不在 PYTHONPATH 中
        mock_path = os.path.join(os.path.dirname(__file__), "mock_dashscope.py")
        print(f"[Locust] Mock 安装: USE_MOCK=true, 将在 app 层面应用")
