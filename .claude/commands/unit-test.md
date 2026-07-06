请帮我为当前项目的代码创建或更新单元测试，并执行测试，给出测试报告。

## 项目特点

本项目是 Python (FastAPI) 后端 + Vue 3 (TypeScript) 前端：
- 后端测试使用 **pytest**（`python -m pytest`）
- 前端测试使用 **Vitest**（`npx vitest run`）

## 执行步骤

### 1. 分析阶段
- 阅读项目中的核心逻辑文件，识别可测试的纯函数
- 后端优先测试：
  - `app/core/security.py` — JWT 令牌、密码哈希
  - `app/rag/chunker.py` — 文档分块逻辑
  - `app/schemas/*.py` — Pydantic 数据校验
  - `app/utils/cache.py` — 缓存逻辑
- 前端优先测试：
  - `src/utils/` — 工具函数
  - `src/stores/` — 状态管理中的纯计算逻辑
  - API 请求/响应数据转换函数

### 2. 编写测试阶段
- **后端测试**放在 `backend/tests/` 目录下，使用 pytest
- **前端测试**放在 `frontend/src/__tests__/` 目录下，使用 Vitest
- 每个函数至少覆盖：
  - ✅ 正常情况（正常输入 → 正确输出）
  - ✅ 边界情况（空数据、极限值、缺失参数）
  - ✅ 异常情况（非法输入、类型错误）

### 3. 执行测试阶段
```bash
# 后端（需要先安装 pytest）
cd backend && pip install pytest pytest-asyncio && python -m pytest tests/ -v

# 前端（需要先安装 vitest）
cd frontend && npm install -D vitest && npx vitest run
```

### 4. 测试报告
执行完毕后给出清晰的通过/失败统计，有失败时标注原因。

## 注意事项
- 后端只测试纯函数，不测试需要数据库/网络的函数
- 前端只测试纯逻辑，不测试 DOM 操作
- 测试之间互相隔离
- 不修改源码逻辑来迁就测试
