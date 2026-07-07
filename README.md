<p align="center">
  <h1 align="center">🔍 LangChain RAG 企业级知识库问答系统</h1>
  <p align="center">
    <strong>基于 LangChain + 阿里云百炼 + Vue 3 的电商商品知识库 RAG 问答系统</strong>
  </p>
  <p align="center">
    <img src="https://img.shields.io/badge/Python-3.11+-blue?logo=python" alt="Python">
    <img src="https://img.shields.io/badge/FastAPI-0.110+-009688?logo=fastapi" alt="FastAPI">
    <img src="https://img.shields.io/badge/Vue-3.x-4FC08D?logo=vuedotjs" alt="Vue">
    <img src="https://img.shields.io/badge/LangChain-0.3+-1C3C3C?logo=langchain" alt="LangChain">
    <img src="https://img.shields.io/badge/MySQL-9.7-4479A1?logo=mysql" alt="MySQL">
    <img src="https://img.shields.io/badge/ChromaDB-0.5+-orange" alt="ChromaDB">
    <img src="https://img.shields.io/badge/license-MIT-green" alt="License">
    <img src="https://github.com/lightboat37/VibeCoding-LangChain-RAG/actions/workflows/test.yml/badge.svg" alt="Tests">
  </p>
  <p align="center">
    <a href="#-功能特性">功能特性</a> ·
    <a href="#-系统架构">系统架构</a> ·
    <a href="#-快速开始">快速开始</a> ·
    <a href="#-压力测试">压力测试</a> ·
    <a href="#-项目结构">项目结构</a>
  </p>
</p>

---

## ✨ 功能特性

| 模块 | 功能 | 说明 |
|------|------|------|
| 🔐 **用户管理** | 注册 / 登录 / 修改密码 | JWT 认证 + bcrypt 加密 |
| 💬 **RAG 问答** | 知识库智能问答 + 流式输出 | SSE 流式 + 引用溯源 |
| 📚 **知识库管理** | 文档上传 / 向量化 / 检索 | PDF/Word/TXT/Markdown/CSV/Excel |
| 👥 **多用户多会话** | 独立会话列表 + 历史持久化 | 多轮对话上下文记忆 |
| 👑 **权限控制** | admin 管理员 + 普通用户 | 知识库管理权限隔离 |
| ⚡ **性能优化** | Query 改写 + Rerank + 缓存 + 连接池 | 100 并发错误率 < 2% |

## 🏗 系统架构

```
┌──────────────────────────────────────────────────────────────┐
│                   浏览器 (Vue 3 + Element Plus)                │
│   ┌────────┐  ┌──────────┐  ┌──────────┐  ┌──────────────┐  │
│   │ 登录注册│  │ 问答对话  │  │ 会话列表  │  │ 知识库管理   │  │
│   └────────┘  └──────────┘  └──────────┘  └──────────────┘  │
└──────────────────────────────────────────────────────────────┘
                              │ HTTP / SSE
                              ▼
┌──────────────────────────────────────────────────────────────┐
│                  FastAPI 后端 (uvicorn 4 workers)             │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │  CORS │ JWT 鉴权 │ 请求日志 │ 限流 │ 全局异常           │ │
│  └─────────────────────────────────────────────────────────┘ │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌───────────────┐  │
│  │ /api/auth│ │/api/chat │ │/api/conv │ │ /api/kb       │  │
│  └──────────┘ └──────────┘ └──────────┘ └───────────────┘  │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │              LangChain RAG 引擎                          │ │
│  │  文档加载 → 智能分块 → Embedding → ChromaDB 存储        │ │
│  │  检索链路：Query 改写 → 向量检索 → Rerank → 生成        │ │
│  └─────────────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────────┘
         │              │                   │
         ▼              ▼                   ▼
   ┌──────────┐  ┌────────────┐  ┌───────────────────┐
   │  MySQL   │  │  ChromaDB  │  │ 阿里云百炼 API     │
   │  会话/用户│  │  向量存储   │  │ qwen-plus / v3    │
   └──────────┘  └────────────┘  └───────────────────┘
```

## 🚀 快速开始

### 环境要求

- Python 3.11+
- Node.js 18+
- MySQL 8.0+ (或 SQLite 免安装)
- 阿里云百炼 API Key ([免费获取](https://dashscope.console.aliyun.com/apiKey))

### 1. 配置

```bash
cd backend
cp .env.example .env   # 编辑 .env 填入 DASHSCOPE_API_KEY
```

### 2. 后端

```bash
cd backend
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt
python main.py                 # 启动 http://localhost:8000
```

### 3. 前端

```bash
cd frontend
npm install
npm run dev                    # 启动 http://localhost:5173
```

### 4. 访问

| 角色 | 用户名 | 密码 |
|------|--------|------|
| 管理员 | `admin` | `123456` |
| 普通用户 | 注册即用 | 自定义 |

## 📊 压力测试

### 性能演进

| 阶段 | 数据库 | 关键优化 | 100 并发错误率 |
|:---:|--------|----------|:---:|
| 1 | SQLite | 原始 | **47.7%** |
| 2 | MySQL | 驱动切换 | 21.5% |
| 3 | MySQL | 连接池扩容 + DB 会话拆分 | 10.4% |
| 4 | MySQL | Post-stream 重试 + 4 workers | **1.97%** ✅ |

### 最终指标（100 并发 · 3 分钟 · Mock API）

| 指标 | 数值 |
|------|------|
| **总错误率** | 1.97% (全为 OS 层 TCP Reset) |
| **SSE 首字延迟 P50** | 55s |
| **SSE 聊天成功率** | 100% |
| **会话创建成功率** | 100% |

### 运行压测

```bash
cd backend
set STRESS_TEST_MODE=true
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4 --backlog 2048
# 另开终端
locust -f tests/load/locustfile.py --host http://localhost:8000
```

## 🛠 技术栈

| 层级 | 技术 | 说明 |
|------|------|------|
| **LLM** | 阿里云百炼 qwen-plus | 流式生成 + Query 改写 |
| **Embedding** | text-embedding-v3 | 1024 维向量 |
| **Rerank** | gte-rerank | 检索结果重排序 |
| **向量库** | ChromaDB | HNSW 索引 + 余弦相似度 |
| **数据库** | MySQL 8.0+ / SQLite | 双模式支持 |
| **后端** | FastAPI + LangChain | 异步 + SSE 流式 |
| **前端** | Vue 3 + Element Plus + Pinia | SPA |
| **认证** | JWT + bcrypt | 无状态认证 |
| **缓存** | diskcache | 磁盘持久化缓存 |
| **测试** | pytest + vitest + Locust | 单元 + 组件 + 压力 |

## 📁 项目结构

```
langchain-rag-system/
├── backend/
│   ├── main.py                  # FastAPI 入口
│   ├── config.py                # 配置管理
│   ├── .env                     # 环境变量 (API Key)
│   └── app/
│       ├── api/                 # 路由层 (auth/chat/conversations/kb)
│       ├── core/                # 核心模块 (security/database/middleware)
│       ├── models/              # ORM 模型 (user/conversation/message/document)
│       ├── schemas/             # Pydantic 验证
│       ├── services/            # 业务逻辑
│       ├── rag/                 # RAG 引擎 (ingestion/retrieval/generation/reranker)
│       └── utils/               # 工具 (cache/logger)
├── frontend/
│   └── src/
│       ├── views/               # 页面组件
│       ├── components/          # 通用组件
│       ├── stores/              # Pinia 状态管理
│       ├── api/                 # API 封装 + SSE 客户端
│       └── router/              # 路由 + 导航守卫
├── backend/tests/
│   ├── test_*.py                # pytest 单元测试 (42 个)
│   └── load/                    # Locust 压力测试套件
└── README.md
```

## 🔥 亮点

- **RAG 全链路**：Query 改写 → Embedding → ChromaDB 检索 → Rerank 重排 → LLM 流式生成 → SSE 推送
- **企业级并发**：MySQL 连接池 + DB 会话拆分 + 多 worker，100 并发错误率 < 2%
- **引用溯源**：每个回答附带知识库来源片段，前端卡片展示
- **多轮对话**：对话历史感知 + 指代消解（"它呢？"→"iPhone 15 电池呢？"）
- **Mock 压测**：本地 Mock DashScope API，零成本验证系统并发极限
- **双数据库**：开发用 SQLite 零配置，生产切 MySQL 一行配置

---

<p align="center">
  <sub>Made with ❤️ for Graduation Project 2024 · Powered by LangChain + Alibaba Cloud Bailian</sub>
</p>
