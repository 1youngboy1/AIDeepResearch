@echo off
REM ============================================================
REM  DeepResearch 后端启动脚本 (uvicorn 模式)
REM  双击运行,或终端: .\run_backend.bat
REM  停服: Ctrl+C
REM ============================================================

REM 切到 UTF-8 代码页,避免 Windows GBK 把 .env 中文注释读崩
chcp 65001 >nul

REM 必带的两个环境变量,不加会导致 .env 中文注释解码失败
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8

REM 任务总超时(秒),防止卡死任务堆积。默认 30 分钟(覆盖 medium effort 完整链路)
if not defined TASK_TIMEOUT_SECONDS set TASK_TIMEOUT_SECONDS=1800

REM 切到 .bat 所在的 backend 目录
cd /d "%~dp0"

echo.
echo ============================================================
echo  启动 DeepResearch 后端 (uvicorn)
echo  - API    http://127.0.0.1:8000
echo  - TASK_TIMEOUT_SECONDS=%TASK_TIMEOUT_SECONDS%
echo ============================================================
echo.

"D:\LLM leran\deepreseach\.venv\Scripts\uvicorn.exe" agent.app:app --host 127.0.0.1 --port 8000 --log-level info

REM 异常退出时给个提示
if errorlevel 1 (
  echo.
  echo [ERROR] uvicorn 启动失败,按任意键退出查看错误
  pause >nul
)
