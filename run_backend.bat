:: set APP_TOKEN=你的LLM API Key
:: set LLM_BASE_URL=你的LLM服务URL

:: set MCP_APP_ID=你的MCP工具ID
:: 明确禁用 LangSmith/LangChain 追踪
@REM set LANGCHAIN_TRACING_V2=false
@REM set LANGCHAIN_ENDPOINT=
@REM set LANGCHAIN_API_KEY=
@REM set LANGCHAIN_PROJECT=
:: LANGSMITH_API_KEY=你的LangSmith API

:: 强制 UTF-8，避免 Windows GBK 读 .env 时报错（python-dotenv 解析中文注释）
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8

cd /d "%~dp0backend"
pip install -e .
langgraph dev --no-browser --no-reload --allow-blocking
::langgraph serve