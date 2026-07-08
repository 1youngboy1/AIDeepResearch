#!/bin/bash
# ============================================================
#  DeepResearch 后端启动脚本 (macOS / Linux)
#  用法: ./run_backend.sh
#  停服: Ctrl+C
# ============================================================

# 切到脚本所在目录的 backend 目录
cd "$(dirname "$0")"

# 必带的两个环境变量,避免 .env 中文注释解码失败
export PYTHONUTF8=1
export PYTHONIOENCODING=utf-8

# 任务总超时(秒),默认 30 分钟
export TASK_TIMEOUT_SECONDS=${TASK_TIMEOUT_SECONDS:-1800}

# venv 路径:优先 backend/.venv,否则用项目根目录 .venv
if [ -f ".venv/bin/uvicorn" ]; then
    UVICORN=".venv/bin/uvicorn"
elif [ -f "../.venv/Scripts/uvicorn.exe" ]; then
    UVICORN="../.venv/Scripts/uvicorn.exe"
elif [ -f "../.venv/bin/uvicorn" ]; then
    UVICORN="../.venv/bin/uvicorn"
else
    echo "[ERROR] 找不到 uvicorn,请先创建 .venv 或安装依赖:"
    echo "        python -m venv .venv && source .venv/bin/activate"
    echo "        pip install -e ."
    exit 1
fi

echo "============================================================"
echo "  启动 DeepResearch 后端 (uvicorn)"
echo "  - API    http://127.0.0.1:8000"
echo "  - TASK_TIMEOUT_SECONDS=$TASK_TIMEOUT_SECONDS"
echo "============================================================"

exec "$UVICORN" agent.app:app --host 127.0.0.1 --port 8000 --log-level info