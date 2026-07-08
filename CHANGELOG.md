# 更新日志

本项目所有值得注意的变更都会记录在此文件。

格式基于 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)。

## [Unreleased]

### 安全
- 修复 `backend/test/test_agent.py` 硬编码 3 个真实 API Key 的严重安全风险 (MiniMax LLM / 阿里百炼 MCP / Google Gemini)
- `test_agent.py` 改为从环境变量读取,缺失时抛 `RuntimeError`
- 新增 `SECURITY.md` 详细说明安全策略和密钥泄露应急流程

### 文档
- 重写 `README.md` 全面对齐 uvicorn :8000 启动模式
- 新增 `LICENSE` (MIT)
- 新增 `CONTRIBUTING.md`
- 新增 `CHANGELOG.md`
- 新增 `.github/ISSUE_TEMPLATE/` + PR 模板

## [1.0.0] - 2026-07-08

### 重大变更
- 后端启动从 `langgraph dev` (端口 2024) 切换到 `uvicorn agent.app:app` (端口 8000)
- **原因**:`langgraph dev` 在多轮 astream + checkpointer 场景下有自杀 bug,会触发 "Shutting down remote graphs" 退栈
- 影响:所有 `run_backend.bat` / `vite.config.ts` 代理端口需要同步更新

### 修复
- 修复 React 18.3.1 + Radix UI Slot 触发的 `removeChild: not a child of this node` race
  - React 升级到 `^19.0.0`
  - `@radix-ui/react-slot` 锁定到 `1.2.2`(不带 caret)
- 删除 `@sentry/react` 整包(与项目无关,且引入额外 race)
- 修复 LangGraph checkpointer 复用 task_id 导致"重新生成计划"内容不变的问题
  - 前端 `useResearchStream.ts` 在 `extra?.planStatus === "unconfirmed"` 时清空 `taskIdRef`,让后端生成新 task_id
  - 新 task_id → 新 thread_id → LLM 看到全新 messages → 进度条真推进(30% → 70%)

### 新增
- 抢占式取消机制:用户发新问题时自动打断正在跑的老任务
  - `task_queue.py` 新增 `_current_running_task_id` + `_cancel_current_task` 全局标志
  - `enqueue_task` 入队前检测并设取消标志 + 推 cancelled 事件
  - astream 循环顶端检查 flag 立即 break
- 任务总超时兜底 `TASK_TIMEOUT_SECONDS=1800`(默认 30 分钟)
  - 防止单任务卡死占用 worker 永远不释放
  - astream 循环顶端检查超时,超时强制 break + 推 error 事件
- Plan 阶段 prompt 增加"模式 A/B/C"判断规则
  - 模式 A:用户首次提问 → 输出初始 plan(30%)
  - 模式 B:用户回答之前的待确认问题 → 整合 + 进度推进 + 删除已回答的
  - 模式 C:用户补充新信息 → 整合 + 小幅推进

### 配置
- 前端 `vite.config.ts` 代理端口 2024 → 8000
- `backend/run_backend.bat` 启动命令改为 `uvicorn agent.app:app --host 127.0.0.1 --port 8000`
- 删除 `backend/run_uvicorn.bat`(已合并到 `run_backend.bat`)
- 任务超时 `TASK_TIMEOUT_SECONDS` 默认 600 → 1800

### 已知问题
- MiniMax-M3 等部分国产 LLM 多轮 plan 整合能力有限(即使 prompt 已改进,内容变化幅度仍小于 GPT-4 / Claude 等强模型)
  - 临时方案:前端"重新生成计划"用新 task_id 绕过 LangGraph checkpointer 复用
  - 根本解决:换更强的 LLM(Claude / GPT-4 / 千问官方)
- 部分国产 LLM 内容审核严格,军事 / 涉政 / 部分 AI 安全话题会在 `_critique` 节点触发 HTTP 422
  - 详见 README "已知问题与限制"

### 清理
- 删除调试用的测试脚本:`test_replan.py` / `test_replan_v2.py` / `e2e_full.py`
- 删除调试日志:`test_replan_v2.log` / `test_replan_v3.log` / `test_replan_v4.log` / `uvicorn_run.log`
- 删除调试产物目录 `backend/e2e_run/`

---

## 版本说明

- 重大变更 / Breaking Changes 在 `### 重大变更` 段
- 新增功能在 `### 新增` 段
- Bug 修复在 `### 修复` 段
- 文档改动在 `### 文档` 段
- 配置改动在 `### 配置` 段
- 安全相关在 `### 安全` 段

[Unreleased]: https://github.com/<your-username>/DeepResearch/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/<your-username>/DeepResearch/releases/tag/v1.0.0