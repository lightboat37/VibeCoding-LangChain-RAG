# LangChain RAG 企业级知识库问答系统

基于 **LangChain + 阿里云百炼 + Vue 3** 的电商商品知识库 RAG 问答系统。

## 功能特性

- 🔐 **用户管理**：注册、登录、修改密码，JWT 认证
- 💬 **RAG 问答**：基于知识库的智能问答，流式输出，引用溯源
- 📚 **知识库管理**：支持 PDF/Word/TXT/Markdown/CSV/Excel 文档上传与向量化
- 👥 **多用户多会话**：每个用户独立的会话列表，历史记录持久化
- 👑 **权限控制**：管理员 admin 拥有知识库管理权限，普通用户仅可问答
- ⚡ **性能优化**：Query 改写、Rerank 重排序、结果缓存、批量 Embedding

## 技术栈

| 层级 | 技术 |
|------|------|
| 前端 | Vue 3 + TypeScript + Element Plus + Pinia |
| 后端 | Python FastAPI + LangChain |
| LLM | 阿里云百炼 DashScope (qwen-plus) |
| Embedding | text-embedding-v3 |
| 向量库 | ChromaDB |
| 数据库 | SQLite（可切换 MySQL） |
| 缓存 | diskcache |

## 快速开始

### 1. 环境要求

- Python 3.11+
- Node.js 18+
- 阿里云百炼 API Key（[获取地址](https://dashscope.console.aliyun.com/apiKey)）

### 2. 配置 API Key

编辑 `backend/.env` 文件：

```env
DASHSCOPE_API_KEY=你的百炼API密钥
```

### 3. 启动后端

```bash
cd backend

# 创建虚拟环境（推荐）
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # macOS/Linux

# 安装依赖（使用清华镜像加速）
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

# 启动服务
python main.py
```

后端运行在 `http://localhost:8000`，API 文档在 `http://localhost:8000/docs`

### 4. 启动前端

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

前端运行在 `http://localhost:5173`

### 5. 访问系统

- 浏览器打开 `http://localhost:5173`
- **管理员**：用户名 `admin`，密码 `123456`
- **普通用户**：先注册账号，然后登录

### 6. 上传知识库文档（管理员）

1. 使用 admin 账号登录
2. 点击顶部导航 "知识库管理"
3. 上传电商商品相关文档
4. 等待文档处理完成（状态变为"已完成"）
5. 切换回"问答"页面开始提问

## API 接口

| 模块 | 路径 | 说明 |
|------|------|------|
| 认证 | POST `/api/auth/register` | 注册 |
| 认证 | POST `/api/auth/login` | 登录 |
| 会话 | GET/POST `/api/conversations` | 会话列表/创建 |
| 问答 | POST `/api/chat/{id}` | SSE 流式问答 |
| 知识库 | POST `/api/kb/documents/upload` | 上传文档 |
| 知识库 | GET `/api/kb/documents` | 文档列表 |

完整 API 文档访问 `http://localhost:8000/docs`

## 项目结构

```
langchain-rag-system/
├── backend/
│   ├── main.py                 # FastAPI 入口
│   ├── config.py               # 配置管理
│   ├── .env                    # 环境变量
│   ├── app/
│   │   ├── api/                # API 路由
│   │   ├── core/               # 安全、数据库、中间件
│   │   ├── models/             # 数据库模型
│   │   ├── schemas/            # Pydantic 模型
│   │   ├── services/           # 业务逻辑
│   │   ├── rag/                # RAG 引擎
│   │   │   ├── embeddings.py   # Embedding 封装
│   │   │   ├── vector_store.py # ChromaDB 操作
│   │   │   ├── chunker.py      # 文档分块
│   │   │   ├── ingestion.py    # 文档摄入管道
│   │   │   ├── retrieval.py    # 检索链
│   │   │   ├── reranker.py     # Rerank 重排序
│   │   │   └── generation.py   # 生成链
│   │   └── utils/              # 工具函数
│   └── data/                   # 数据目录
├── frontend/
│   ├── src/
│   │   ├── views/              # 页面组件
│   │   ├── components/         # 通用组件
│   │   ├── stores/             # Pinia 状态
│   │   ├── api/                # API 封装
│   │   └── router/             # 路由
│   └── vite.config.ts
└── README.md
```

## RAG 管道

```
上传文档 → 格式解析 → 智能分块 → 批量向量化 → ChromaDB 存储
用户提问 → Query 改写 → 向量检索 → Rerank 重排序 → LLM 流式生成 → 带引用回答
```

## 默认账号

| 用户名 | 密码 | 角色 |
|--------|------|------|
| admin | 123456 | 管理员 |
