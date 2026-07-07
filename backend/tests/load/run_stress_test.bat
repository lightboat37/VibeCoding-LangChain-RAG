@echo off
chcp 65001 >nul
title LangChain RAG 压力测试

echo ===========================================================
echo   LangChain RAG 企业级知识库问答系统 - 压力测试
echo ===========================================================
echo.

cd /d "%~dp0..\.."

echo [1/4] 检查依赖...
python -c "import locust" >nul 2>&1
if %errorlevel% neq 0 (
    echo   [FAIL] 未安装 locust，正在安装...
    pip install locust -q
)
echo   [OK] locust 已就绪

echo.
echo [2/4] 准备测试数据...
if not exist "tests\load\test_users.json" (
    echo   生成 100 个测试用户...
    python tests\load\prepare_test_data.py
) else (
    echo   [OK] 测试用户数据已存在
)

echo.
echo [3/4] 启动后端 (STRESS_TEST_MODE + Mock API)...
set STRESS_TEST_MODE=true
set USE_MOCK=true
start "RAG Backend [Stress Test]" cmd /c "python -m uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4 --no-access-log --log-level warning"

echo   等待后端启动...
timeout /t 3 /nobreak >nul

echo.
echo [4/4] 启动 Locust Web UI...
echo.
echo   打开浏览器访问: http://localhost:8089
echo   建议设置:
echo     - Number of users: 5 (先小规模试跑)
echo     - Spawn rate: 3
echo     - Host: http://localhost:8000
echo.

start http://localhost:8089
locust -f tests/load/locustfile.py --host http://localhost:8000

echo.
echo 压力测试结束。按任意键关闭...
pause >nul
