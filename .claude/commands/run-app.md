请帮我启动 LangChain RAG 知识库问答系统：

1. 检查 Python 环境：`python --version`（需要 3.11+）
2. 检查 Node.js 环境：`node --version`（需要 18+）
3. 检查依赖是否安装：
   - 后端：`cd backend && python -c "import uvicorn, fastapi, langchain_core"`
   - 前端：检查 `frontend/node_modules/` 是否存在
4. 启动后端：`cd backend && python -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload`
5. 启动前端：`cd frontend && npm run dev`
6. 打开浏览器：`http://localhost:5173/#/login`

如果启动失败，检查：
- 端口 8000 是否被占用：`netstat -ano | findstr 8000` 然后 `taskkill /F /PID <PID>`
- 依赖是否完整：`cd backend && pip install -r requirements.txt`
