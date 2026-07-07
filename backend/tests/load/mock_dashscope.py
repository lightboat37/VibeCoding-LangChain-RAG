"""
Mock DashScope API - 模拟百炼 API 调用

在 STRESS_TEST_MODE=true 时，替代真实的 dashscope API 调用。
用法：在 app/rag/ 各模块导入前，调用 mock_dashscope.install()

特性：
- 模拟真实 API 延迟（带随机抖动）
- SSE 流式输出预置文本
- 间歇性注入 429 限流错误
- 每次响应有唯一 request_id 便于追踪
"""

import time
import random
import hashlib
import json


# ==================== 配置 ====================

# 各 API 延迟配置 (秒)，格式: (min, max)
LATENCY_CONFIG = {
    "embedding": (0.3, 0.5),   # Embedding: 300-500ms
    "generation": (1.0, 3.0),  # LLM 生成: 1-3s
    "rerank": (0.2, 0.4),      # Rerank: 200-400ms
}

# 每 N 次请求注入 1 次 429 错误 (0 表示不禁用)
ERROR_RATE = 50

# 预置的 LLM 流式响应文本
MOCK_LLM_RESPONSES = [
    "根据知识库中的信息，iPhone 15 的电池容量为 **3349mAh**，相比上一代 iPhone 14 的 3279mAh 有小幅提升。在日常使用中，视频播放时间最长可达 20 小时，流媒体视频播放最长可达 16 小时。",
    "iPhone 15 全系列支持 **USB-C 快充**，使用 20W 及以上适配器，约 30 分钟可充至 50% 电量。同时支持 MagSafe 无线充电（最高 15W）和 Qi 无线充电（最高 7.5W）。",
    "iPhone 15 的屏幕采用 **6.1 英寸 Super Retina XDR 显示屏**，支持 ProMotion 自适应刷新率技术（最高 120Hz），峰值亮度可达 2000 尼特（户外）。屏幕分辨率为 2556×1179 像素。",
    "根据知识库商品信息，AirPods Pro（第二代）采用 **Apple H2 芯片**，主动降噪效果提升最高 2 倍。支持自适应透明模式，可根据环境噪音动态调节。单次充电聆听时间最长 6 小时（开启降噪）。",
    "MacBook Air 15 英寸（M3 芯片）起售价为 **10499 元**，教育优惠价 9699 元。提供午夜色、星光色、深空灰色和银色四种配色。标配 8GB 统一内存 + 256GB 固态硬盘。",
    "关于售后服务，所有产品自购买之日起享受 **1 年有限保修**，支持 14 天无理由退换货（需保持商品完好）。AppleCare+ 服务计划可延长保修至 2 年，并提供每年最多 2 次意外损坏保修服务。",
]

# 知识库商品关键词列表（模拟文档标题）
MOCK_DOC_TITLES = [
    "iPhone 15 商品详情", "iPhone 15 Pro 规格参数",
    "AirPods Pro 产品介绍", "MacBook Air M3 技术规格",
    "售后服务政策", "退换货说明", "Apple Watch 系列对比",
]

_request_counters = {"embedding": 0, "generation": 0, "rerank": 0}


def _simulate_latency(api_type: str):
    """模拟 API 延迟"""
    lo, hi = LATENCY_CONFIG[api_type]
    time.sleep(random.uniform(lo, hi))


def _maybe_error(api_type: str):
    """按概率返回 429 错误"""
    if ERROR_RATE <= 0:
        return None
    _request_counters[api_type] += 1
    if _request_counters[api_type] % ERROR_RATE == 0:
        return MockResponse(
            status_code=429,
            message="Too Many Requests",
            output=None,
        )
    return None


def _random_vector(dim=1024):
    """生成随机向量"""
    return [random.uniform(-1, 1) for _ in range(dim)]


# ==================== Mock 响应类 ====================

class MockResponse:
    def __init__(self, status_code=200, message="", output=None):
        self.status_code = status_code
        self.message = message
        self.output = output


class MockGenerationResponse:
    """模拟 Generation.call 返回值，支持迭代 SSE"""
    def __init__(self, status_code=200, message="", output=None, stream=False, incremental_output=False):
        self.status_code = status_code
        self.message = message
        self.output = output
        self._stream = stream
        self._incremental = incremental_output
        self._tokens = None

    def __iter__(self):
        """SSE 流式迭代"""
        if not self._stream:
            yield self
            return

        text = random.choice(MOCK_LLM_RESPONSES)
        # 按字符拆分模拟 incremental token
        tokens = []
        buffer = ""
        for char in text:
            buffer += char
            if char in "，。；！？、\n" or len(buffer) >= random.randint(3, 8):
                tokens.append(buffer)
                buffer = ""
        if buffer:
            tokens.append(buffer)

        self._tokens = tokens

        for token in tokens:
            time.sleep(random.uniform(0.03, 0.08))  # 模拟 token 间延迟
            choice = MockChoice(MockMessage(content=token if self._incremental else text))
            out = MockOutput(choices=[choice])
            yield MockGenerationResponse(
                status_code=200,
                output=out,
            )


class MockOutput:
    """模拟百炼 API 输出，同时支持属性访问和字典访问"""
    def __init__(self, choices=None, embeddings=None, results=None):
        self.choices = choices or []
        self._embeddings = embeddings
        self._results = results

    @property
    def embeddings(self):
        return self._embeddings

    @embeddings.setter
    def embeddings(self, value):
        self._embeddings = value

    @property
    def results(self):
        return self._results

    @results.setter
    def results(self, value):
        self._results = value

    def __getitem__(self, key):
        """支持 resp.output['embeddings'] 字典式访问"""
        if key == "embeddings":
            return self._embeddings
        if key == "results":
            return self._results
        raise KeyError(key)

    def get(self, key, default=None):
        """支持 result.output.get('results') 字典式访问"""
        if key == "results":
            return self._results or default
        if key == "embeddings":
            return self._embeddings or default
        return default


class MockChoice:
    def __init__(self, message=None):
        self.message = message


class MockMessage:
    def __init__(self, content=""):
        self.content = content


# ==================== Mock API 实现 ====================

def mock_generation_call(model, prompt, api_key, result_format, stream=False,
                         incremental_output=False, max_tokens=None, temperature=None, top_p=None):
    """模拟 Generation.call"""
    error = _maybe_error("generation")
    if error:
        return error

    _simulate_latency("generation")

    if stream:
        text = random.choice(MOCK_LLM_RESPONSES)
        choice = MockChoice(MockMessage(content=text))
        out = MockOutput(choices=[choice])
        return MockGenerationResponse(
            status_code=200,
            output=out,
            stream=True,
            incremental_output=incremental_output,
        )
    else:
        # 非流式（Query改写/标题生成）
        short_responses = ["iPhone 15 的电池容量是多少？", "电池容量和屏幕刷新率", "新品咨询"]
        choice = MockChoice(MockMessage(content=random.choice(short_responses)))
        out = MockOutput(choices=[choice])
        return MockResponse(status_code=200, output=out)


def mock_embedding_call(model, input, api_key):
    """模拟 TextEmbedding.call"""
    error = _maybe_error("embedding")
    if error:
        return error

    _simulate_latency("embedding")

    if isinstance(input, str):
        embeddings = [{"embedding": _random_vector()}]
    else:
        embeddings = [{"embedding": _random_vector()} for _ in input]

    out = MockOutput(embeddings=embeddings)
    return MockResponse(status_code=200, output=out)


def mock_rerank_call(model, query, documents, top_n, api_key):
    """模拟 TextReRank.call"""
    error = _maybe_error("rerank")
    if error:
        return error

    _simulate_latency("rerank")

    n = min(top_n, len(documents))
    # 随机选 top_n 个文档索引
    indices = random.sample(range(len(documents)), n)
    results = [
        {"index": idx, "relevance_score": round(random.uniform(0.3, 0.99), 4)}
        for idx in indices
    ]
    # 按分数降序
    results.sort(key=lambda x: x["relevance_score"], reverse=True)

    out = MockOutput(results=results)
    return MockResponse(status_code=200, output=out)


# ==================== 安装/卸载 Mock ====================

_original_call = None


def install():
    """安装 Mock - 替换 dashscope 模块的函数"""
    global _original_call
    try:
        import dashscope
        from dashscope import Generation, TextEmbedding, TextReRank

        # 替换 Generation.call
        _original_call = Generation.call
        Generation.call = staticmethod(mock_generation_call)

        # 替换 TextEmbedding.call
        TextEmbedding.call = staticmethod(mock_embedding_call)

        # 替换 TextReRank.call
        TextReRank.call = staticmethod(mock_rerank_call)

        print("[Mock] DashScope API Mock 已安装")
        print(f"  Embedding: {LATENCY_CONFIG['embedding'][0]}-{LATENCY_CONFIG['embedding'][1]}s")
        print(f"  Generation: {LATENCY_CONFIG['generation'][0]}-{LATENCY_CONFIG['generation'][1]}s")
        print(f"  Rerank:     {LATENCY_CONFIG['rerank'][0]}-{LATENCY_CONFIG['rerank'][1]}s")
        print(f"  429 注入率: 1/{ERROR_RATE}")
        return True
    except ImportError as e:
        print(f"[Mock] 安装失败: {e}")
        return False


def uninstall():
    """卸载 Mock - 恢复原始 dashscope 函数"""
    global _original_call
    if _original_call is not None:
        from dashscope import Generation
        Generation.call = _original_call
        _original_call = None
        print("[Mock] DashScope API Mock 已卸载")


def get_stats():
    """获取 Mock 统计信息"""
    return {
        "request_counts": dict(_request_counters),
        "latency_config": dict(LATENCY_CONFIG),
        "error_rate": f"1/{ERROR_RATE}",
    }
