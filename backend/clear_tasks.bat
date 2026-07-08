@echo off
REM ============================================================
REM  DeepResearch 任务队列清理脚本
REM  双击即清,无需任何参数
REM
REM  清理内容:
REM    1. 所有挂账任务（worker 领走但没完成的）
REM    2. 主队列里所有待办任务
REM    3. 所有事件流(供前端 SSE 消费的进度历史)
REM
REM  不影响:
REM    - worker 进程本身
REM    - 数据库里的 UserThread 关联
REM    - LangGraph checkpoint 数据
REM ============================================================

chcp 65001 >nul
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8

cd /d "%~dp0"

"D:\LLM leran\deepreseach\.venv\Scripts\python.exe" clear_tasks.py

echo.
pause >nul