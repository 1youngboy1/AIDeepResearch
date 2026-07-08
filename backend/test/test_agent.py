from agent.base_agent import *
import os

# ⚠️ 安全提醒:本文件不要硬编码任何 API key！
# 所有凭证必须从环境变量读取(通过 .env 或系统环境变量)。
# 调用前请确保已在 backend/.env 里配置以下四项:
#   APP_TOKEN=
#   LLM_BASE_URL=
#   MCP_APP_ID=
#   GEMINI_API_KEY=
#
# 如果你是从旧版本迁过来,之前可能硬编码过 key,
# 请立即在对应云厂商控制台撤销旧 key 并重新生成。

if __name__ == '__main__':
    # 缺一不可:任何 key 缺失就明确报错,不要 fallback 到硬编码值
    required = ('APP_TOKEN', 'LLM_BASE_URL', 'MCP_APP_ID')
    missing = [k for k in required if not os.getenv(k)]
    if missing:
        raise RuntimeError(
            f"缺少环境变量: {', '.join(missing)}。请在 backend/.env 配置后重试。"
        )

    agent = Agent()
    response = agent("中国的首都是哪里？")