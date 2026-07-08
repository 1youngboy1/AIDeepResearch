# Security Policy

## 支持的版本

| 版本 | 支持状态 |
|---|---|
| 最新 main 分支 | ✅ 积极维护 |
| 旧版本 | ❌ 不再维护,请升级到最新 |

## ⚠️ 已发现的安全风险(2026-07)

### 历史事件:test_agent.py 硬编码 API Key

**问题**:`backend/test/test_agent.py` 在早期版本中硬编码了 3 个真实 API Key:
- `APP_TOKEN` (MiniMax LLM)
- `MCP_APP_ID` (阿里百炼 Web 搜索)
- `GEMINI_API_KEY` (Google Gemini)

**修复**:`test_agent.py` 已改为从环境变量读取,缺失时抛 `RuntimeError`。
**影响范围**:仅本地开发测试,**未上传到任何 GitHub 仓库**。

**如果你之前 fork / clone 过这个仓库(无论本地还是 GitHub):**

1. **立即**在你用过的云厂商控制台撤销上述 3 个 Key:
   - MiniMax / MiniMax 控制台
   - 阿里云百炼控制台
   - Google Cloud Console (Gemini API Key)
2. 重新生成新 Key
3. 更新到本仓库最新版本(`backend/test/test_agent.py` 已修复)
4. 在新版本中只通过 `backend/.env` 配置 Key

### 上传 GitHub 前的自检

提交代码前请确认以下检查项:

- [ ] `backend/.env` **不**会被 git 追踪(`backend/.env` 已在 `.gitignore`)
- [ ] `git grep -E "sk-[a-zA-Z0-9]{20,}|AIza[a-zA-Z0-9]{30,}"` 返回空
- [ ] `git status` 没有未追踪的 `.env` 文件
- [ ] 任何测试 fixture 里的 Key 都是占位符(如 `test-mcp-app-id`)

## 报告新发现的漏洞

如果你发现了安全漏洞,**请不要在 GitHub Issues 公开**,改为:

1. 邮件联系: `<your-email@example.com>`(替换为你的邮箱)
2. 或 GitHub Security Advisories:`https://github.com/<your-username>/DeepResearch/security/advisories/new`

请提供:
- 漏洞描述
- 复现步骤
- 影响范围
- 你的联系信息

我们承诺 **48 小时内**响应关键安全漏洞。

## 安全设计原则

本项目涉及以下敏感面:

| 资产 | 存储方式 |
|---|---|
| LLM API Key | `backend/.env`(gitignored),通过 `os.getenv()` 读取 |
| 用户密码 | bcrypt 哈希存储,明文不入库 |
| Session Cookie | Redis 持久化,HttpOnly + SameSite=Lax |
| 数据库连接串 | `backend/.env` |
| Web 搜索 MCP ID | `backend/.env` |
| LangGraph checkpoint state | Redis,TTL 7 天 |

**核心规则**:**任何凭证都不能进 git**。CI 应该在 PR 阶段 grep 检测。

## 依赖安全

- 后端:LangChain / LangGraph 生态,定期升级到最新稳定版
- 前端:Radix UI 锁定 1.2.2(避免 React reconciler race),其他依赖跟随 npm audit
- 基础设施:PostgreSQL / Redis / Milvus 用 Docker 官方镜像

定期跑 `pip-audit`(后端)和 `npm audit`(前端)检查已知漏洞。

---

最后更新:2026-07-08