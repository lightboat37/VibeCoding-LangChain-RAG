# LangChain RAG 系统压力测试

## 快速开始

### 方式一：一键启动（Windows）

```bash
cd backend
tests\load\run_stress_test.bat
```

这会自动完成：测试数据准备 → 启动后端(Mock模式) → 打开 Locust Web UI。

### 方式二：手动分步执行

```bash
cd backend

# 1. 准备测试数据（仅首次需要）
python tests/load/prepare_test_data.py

# 2. 启动后端（Mock 模式）
set STRESS_TEST_MODE=true
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4 --no-access-log --log-level warning

# 3. 另开终端，启动 Locust
locust -f tests/load/locustfile.py --host http://localhost:8000
```

### 方式三：真实 API 基线测试

```bash
cd backend

# 测试百炼 API 的实际延迟和限流阈值
python tests/load/api_baseline_test.py

# 结果保存在 tests/load/api_baseline.json
```

## Locust 参数设置建议

| 阶段 | Users | Spawn Rate | 目的 |
|------|-------|------------|------|
| 验证 | 5 | 1 | 确认脚本流程正确 |
| 小规模 | 10 | 2 | 测真实API延迟基线 |
| 中规模 | 30 | 3 | 观察瓶颈出现点 |
| 大规模 | 50 | 3 | Mock模式验证框架极限 |
| 全规模 | 100 | 3 | 最终压测报告 |

## 关键指标

在 Locust Web UI 中可以查看：

- **Statistics**: 各接口的 P50/P95/P99 响应时间
- **Charts**: 实时 TPS、响应时间、用户数曲线
- **SSE First Token**: 从发送请求到收到第一个 token 的延迟
- **SSE Stream Total**: SSE 完整流结束时间

## Mock 模式说明

设置 `STRESS_TEST_MODE=true` 后：
- SQLite 开启 WAL 模式（减少写锁冲突）
- SQL echo 关闭（减少日志 I/O）
- DashScope API 调用替换为本地 Mock（避免 API 限流和费用）
- Mock 延迟：Embedding 300-500ms, LLM 1-3s, Rerank 200-400ms
- Mock 每 50 次请求注入 1 次 429 错误

不使用 Mock（真实 API）时：
- 需要配置有效的 DASHSCOPE_API_KEY
- 建议并发不超过 10（受百炼 API QPS 限制）
- 会产生 API 调用费用

## 目录结构

```
backend/tests/load/
├── README.md                 # 本文件
├── locustfile.py             # Locust 主压测脚本
├── prepare_test_data.py      # 生成 100 测试用户
├── mock_dashscope.py         # Mock DashScope API
├── api_baseline_test.py      # 真实 API 基线测试
├── run_stress_test.bat       # Windows 一键启动
└── test_users.json           # 测试用户数据（gitignored）
```
