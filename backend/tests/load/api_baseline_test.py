"""
DashScope API 基线测试脚本

小规模并发测试百炼 API 的实际延迟和限流阈值。
从 1 并发逐步提高到 10 并发，记录每模型的延迟数据。

用法：
  cd backend
  python tests/load/api_baseline_test.py
"""

import sys
import os
import time
import json
import concurrent.futures
from collections import defaultdict

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from dashscope import Generation, TextEmbedding, TextReRank
from config import settings

OUTPUT_FILE = os.path.join(os.path.dirname(__file__), "api_baseline.json")

# 测试用电商问题
TEST_QUERY = "iPhone 15的电池容量是多少？"
TEST_DOCUMENTS = [
    "iPhone 15 配备了 3349mAh 电池，支持最长 20 小时视频播放。",
    "iPhone 15 Pro 采用 A17 Pro 芯片，性能提升显著。",
    "AirPods Pro 第二代支持主动降噪和自适应透明模式。",
    "MacBook Air 15 英寸配备 M3 芯片和 Liquid Retina 显示屏。",
    "Apple Watch Series 9 新增双指互点手势操作。",
]

CONCURRENCY_LEVELS = [1, 2, 3, 5, 7, 10]


def call_embedding():
    """单次 Embedding 调用"""
    start = time.time()
    resp = TextEmbedding.call(
        model=settings.EMBEDDING_MODEL,
        input=TEST_QUERY,
        api_key=settings.DASHSCOPE_API_KEY,
    )
    elapsed = time.time() - start
    return {
        "status": resp.status_code,
        "latency": round(elapsed, 3),
        "message": resp.message if resp.status_code != 200 else "",
    }


def call_generation(stream=True):
    """单次 Generation 调用"""
    start = time.time()
    token_count = 0
    first_token_time = None

    resp = Generation.call(
        model="qwen-turbo",
        prompt=f"用一句话回答：{TEST_QUERY}",
        api_key=settings.DASHSCOPE_API_KEY,
        result_format="message",
        stream=stream,
        incremental_output=True,
        max_tokens=200,
        temperature=0.7,
    )

    if stream:
        for event in resp:
            if event.status_code == 200:
                if event.output.choices[0].message.content:
                    token_count += 1
                    if first_token_time is None:
                        first_token_time = time.time() - start
            else:
                return {
                    "status": event.status_code,
                    "latency": round(time.time() - start, 3),
                    "first_token": None,
                    "tokens": token_count,
                    "message": event.message,
                }
    else:
        if resp.status_code == 200:
            content = resp.output.choices[0].message.content
            token_count = len(content)

    elapsed = time.time() - start
    return {
        "status": 200 if stream else resp.status_code,
        "latency": round(elapsed, 3),
        "first_token": round(first_token_time, 3) if first_token_time else None,
        "tokens": token_count,
        "message": "",
    }


def call_rerank():
    """单次 Rerank 调用"""
    start = time.time()
    resp = TextReRank.call(
        model="gte-rerank",
        query=TEST_QUERY,
        documents=TEST_DOCUMENTS,
        top_n=3,
        api_key=settings.DASHSCOPE_API_KEY,
    )
    elapsed = time.time() - start
    return {
        "status": resp.status_code,
        "latency": round(elapsed, 3),
        "message": resp.message if resp.status_code != 200 else "",
    }


def run_concurrent(func, concurrency, iterations=3):
    """并发执行测试"""
    tasks = concurrency * iterations  # 每个并发级别跑 iterations 轮
    latencies = []
    errors = 0
    first_tokens = []

    with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as executor:
        futures = [executor.submit(func) for _ in range(tasks)]
        for f in concurrent.futures.as_completed(futures):
            result = f.result()
            if result["status"] == 200:
                latencies.append(result["latency"])
                if result.get("first_token"):
                    first_tokens.append(result["first_token"])
            else:
                errors += 1

    latencies.sort()
    return {
        "concurrency": concurrency,
        "total_calls": tasks,
        "errors": errors,
        "avg_latency": round(sum(latencies) / len(latencies), 3) if latencies else 0,
        "p50_latency": round(latencies[len(latencies) // 2], 3) if latencies else 0,
        "p95_latency": round(latencies[int(len(latencies) * 0.95)], 3) if len(latencies) >= 20 else round(latencies[-1], 3) if latencies else 0,
        "p99_latency": round(latencies[int(len(latencies) * 0.99)], 3) if len(latencies) >= 100 else "N/A",
        "min_latency": round(latencies[0], 3) if latencies else 0,
        "max_latency": round(latencies[-1], 3) if latencies else 0,
        "avg_first_token": round(sum(first_tokens) / len(first_tokens), 3) if first_tokens else None,
    }


def main():
    print("=" * 60)
    print("DashScope API 基线测试")
    print(f"LLM Model: {settings.LLM_MODEL}")
    print(f"Embedding: {settings.EMBEDDING_MODEL}")
    print(f"Rerank:    gte-rerank")
    print("=" * 60)

    results = {}

    for name, func in [
        ("embedding", call_embedding),
        ("generation_stream", lambda: call_generation(stream=True)),
        ("generation_sync", lambda: call_generation(stream=False)),
        ("rerank", call_rerank),
    ]:
        print(f"\n--- 测试: {name} ---")
        model_results = []

        for c in CONCURRENCY_LEVELS:
            print(f"  并发={c} ...", end=" ", flush=True)
            r = run_concurrent(func, c)
            model_results.append(r)
            status = "✓" if r["errors"] == 0 else f"✗ ({r['errors']} errors)"
            print(f"{status}  avg={r['avg_latency']}s  p95={r['p95_latency']}s", end="")
            if r.get("avg_first_token"):
                print(f"  first_token={r['avg_first_token']}s", end="")
            print()

            # 如果错误率超过 20%，提前停止
            if r["errors"] > 0 and r["errors"] / r["total_calls"] > 0.2:
                print(f"  ⚠ 错误率过高，跳过更高并发级别")
                break

        results[name] = model_results

    # 保存结果
    output = {
        "config": {
            "llm_model": settings.LLM_MODEL,
            "embedding_model": settings.EMBEDDING_MODEL,
            "rerank_model": "gte-rerank",
        },
        "test_time": time.strftime("%Y-%m-%d %H:%M:%S"),
        "results": results,
        "summary": {
            name: {
                "max_safe_concurrency": _find_max_safe(models),
            }
            for name, models in results.items()
        },
    }

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"\n结果已保存到: {OUTPUT_FILE}")

    # 打印摘要
    print("\n=== 摘要: 各模型安全并发上限 ===")
    for name, info in output["summary"].items():
        print(f"  {name}: {info['max_safe_concurrency']}")


def _find_max_safe(results_list):
    """找到错误率为 0 的最大并发数"""
    safe = 0
    for r in results_list:
        if r["errors"] == 0:
            safe = r["concurrency"]
        else:
            break
    return safe


if __name__ == "__main__":
    main()
