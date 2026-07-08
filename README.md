# DeepResearch

> 基于 LangGraph 的多 Agent 深度研究助手，支持需求澄清、多轮检索、反思循环、自动写作与引用润色。

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/)
[![React](https://img.shields.io/badge/React-19-61dafb.svg)](https://react.dev/)
[![LangGraph](https://img.shields.io/badge/LangGraph-0.2.6+-green.svg)](https://github.com/langchain-ai/langgraph)
[![License](https://img.shields.io/badge/license-MIT-lightgrey.svg)](LICENSE)

---

## 目录

- [项目简介](#项目简介)
- [核心特性](#核心特性)
- [系统架构](#系统架构)
- [技术栈](#技术栈)
- [目录结构](#目录结构)
- [快速开始](#快速开始)
- [环境变量详解](#环境变量详解)
- [API 文档](#api-文档)
- [完整用户流程](#完整用户流程)
- [核心设计决策](#核心设计决策)
- [辅助工具](#辅助工具)
- [已知问题与限制](#已知问题与限制)
- [故障排查](#故障排查)
- [开发与调试](#开发与调试)

---

## 项目简介

DeepResearch 是一个端到端的"主题深度研究"应用。用户提出一个研究主题后，系统会：

1. **需求澄清（Plan 阶段）**：分析问题是否足够聚焦，必要时向用户追问方向选择 — 这是一个 **5 步澄清循环**,把模糊需求转化为精确定义;
2. **多轮检索 + 反思（Research 子图）**：根据初步结果生成查询、调外部 Web 搜索、评估是否充分，不够就再搜一轮;
3. **结构化写作（Writer 子图）**：生成大纲 → 撰写草稿 → Critic 评审 → 引用润色 → 最终报告;
4. **实时流式反馈**：研究过程中每一步通过 SSE 推送到前端，用户可实时看到进度。

适合场景：竞品调研、行业分析、技术选型对比、政策梳理、文献综述等需要"先搜索后总结"的任务。

**亮点**：Human-in-the-loop 设计 — 用户可在 Plan 阶段多轮补充信息,逐步把需求从 30% 清晰度推到 100%,最后点"需求确认"才进入研究+写作。

---

## 核心特性

| 模块 | 能力 |
|---|---|
| **Plan 阶段** | 智能判断问题清晰度;模糊时引导用户选择方向;支持"重新生成计划"反馈注入(5 步澄清循环) |
| **Research 子图** | 查询生成 → Web 搜索 → 反思评估 → 循环直到充分或达上限 |
| **Writer 子图** | 大纲 → 草稿 → Critic 评审 → 引用润色 → 最终报告 |
| **知识库（KB）** | Milvus 存储历史事实;按新鲜度（high/medium/low）自动过滤;可选 Reranker 精排 |
| **任务队列** | Redis Streams 实现;单 worker 串行;**支持抢占式取消**(用户发新问题时打断旧任务) |
| **认证** | Cookie + Redis 会话;bcrypt 密码哈希;PostgreSQL 持久化用户 |
| **流式 UI** | 节点级 token 流;活动时间线;需求清晰度进度可视化 |

---

## 系统架构

```
┌─────────────────────────────────────────────────────────────────┐
│                        Frontend (React 19)                       │
│  Vite + Tailwind 4 + Radix UI(锁定 1.2.2) + LangGraph SDK       │
└────────────────────────────┬────────────────────────────────────┘
                             │ HTTP / SSE (vite proxy :5173 → :8000)
┌────────────────────────────▼────────────────────────────────────┐
│                 FastAPI Backend (uvicorn :8000)                 │
│  ┌─────────────┐  ┌──────────────┐  ┌────────────────────────┐ │
│  │ Plan 阶段   │  │ Research 子图 │  │ Writer 子图             │ │
│  │ generate    │  │ query→search │  │ outline→draft→critic   │ │
│  │ plan        │  │ →critique    │  │ →polish                │ │
│  └──────┬──────┘  └──────┬───────┘  └────────┬───────────────┘ │
│         └─────────────────┴──────────────────┘                  │
│                            ▼                                    │
│      Redis Streams (任务队列 + 事件流) + LangGraph Checkpoint   │
│      + 抢占式取消机制 + TASK_TIMEOUT_SECONDS=1800 兜底          │
└─────────┬───────────────┬──────────────┬────────────────────────┘
          ▼               ▼              ▼
   ┌─────────────┐ ┌─────────────┐ ┌──────────────┐
   │ PostgreSQL  │ │    Redis    │ │    Milvus    │
   │ (用户/线程) │ │(会话/缓存)   │ │ (向量知识库) │
   └─────────────┘ └─────────────┘ └──────────────┘
```

外部依赖：

- **LLM API**：兼容 OpenAI 协议（默认使用 MiniMax-M3，可换千问/Claude 等）
- **Embedding 服务**：OpenAI 兼容的 `/v1/embeddings`（默认指向本地 BGE-m3 :9999）
- **Web 搜索 MCP**：阿里百炼 MCP 搜索（DASHSCOPE_APP_ID）

---

## 技术栈

**后端**：Python 3.11 · FastAPI · LangGraph 0.2.6+ · LangChain · SQLAlchemy[asyncio] · asyncpg · pymilvus · redis-py · loguru · bcrypt · dashscope

**前端**：React 19.0.0 · TypeScript 5.7 · Vite 6 · Tailwind 4 · Radix UI · @langchain/langgraph-sdk · react-markdown · remark-gfm · lucide-react

**基础设施**：PostgreSQL · Redis 7+ · Milvus 2.5+ · Docker Compose

> ⚠️ **不要用 `langgraph dev` 启动后端**(老的开发服务器,跟我们的任务队列架构不兼容,有自杀 bug)。统一用 `uvicorn agent.app:app` 跑 FastAPI。详见 [故障排查 - "Shutting down remote graphs" 错误](#shutting-down-remote-graphs-后端自杀)。

---

## 目录结构

```
DeepResearch/
├── backend/
│   ├── src/agent/
│   │   ├── app.py                # FastAPI 入口 + lifespan 管理
│   │   ├── graph.py              # 主图编排（Plan → Research → Writer）
│   │   ├── task_queue.py         # Redis Streams 任务队列 + SSE + 抢占式取消
│   │   ├── configuration.py      # 配置管理
│   │   ├── state.py              # LangGraph 状态定义
│   │   ├── prompts.py            # 提示词模板（plan_instructions 含 5 步澄清循环 + 模式 A/B/C）
│   │   ├── post.py               # 后处理（markdown 清洗等）
│   │   ├── utils.py              # 工具函数
│   │   ├── base_agent.py         # Agent 基类
│   │   ├── reranker.py           # 交叉编码器精排
│   │   ├── search_cache.py       # 搜索结果 Redis 缓存
│   │   ├── logger.py             # loguru 配置 + 请求日志
│   │   ├── exceptions.py         # 自定义异常
│   │   ├── auth/                 # 登录 + Cookie 会话
│   │   ├── db/                   # SQLAlchemy 模型 + 引擎
│   │   ├── kb/                   # Milvus fact_store
│   │   ├── sub_agents/           # research_agent / writer_agent 子图
│   │   └── llm/                  # LLM 调用封装
│   ├── langgraph.json            # LangGraph 入口声明（保留,用于图的可视化导入,但启动不用 langgraph dev）
│   ├── pyproject.toml
│   ├── .env.example
│   ├── run_backend.bat           # 【Windows 启动入口】uvicorn :8000
│   ├── run_backend.sh            # 【Linux/Mac 启动入口】
│   ├── clear_tasks.bat / .py     # 任务队列清理工具
│   └── e2e_test.py               # 端到端回归测试
├── frontend/
│   ├── src/
│   │   ├── App.tsx               # 主组件，路由 stream 通道
│   │   ├── components/           # ChatMessagesView / InputForm / PlanActionBar / ActivityTimeline 等
│   │   └── lib/                  # useResearchStream（核心 hook）/ api
│   ├── package.json
│   ├── vite.config.ts            # 【代理端口 8000,不是 2024】
│   └── run_frontend.bat          # 【前端启动入口】vite :5173
├── run.sh                        # 一键启动(可选)
├── run_eval.bat                  # 评测脚本
└── README.md                     # ← 你正在看的文件
```

---

## 快速开始

### 1. 启动基础设施（PostgreSQL + Redis + Milvus + Embedding）

自行用 Docker 拉起 PostgreSQL / Redis / Milvus,Embedding 服务推荐本地跑 [BGE-m3](https://huggingface.co/BAAI/bge-m3):

```bash
docker run -d --name bge-m3 -p 9999:80 \
  ghcr.io/gao-xiao-ai/text2vec-bge-m3:latest
# 或自行用 sentence-transformers / vllm / Xinference 启动
```

确认：
- PostgreSQL `deepresearch` 数据库已创建
- Redis 监听 `6379` 端口
- BGE-m3 服务在 `http://localhost:9999/v1`

### 2. 配置环境变量

打开 `backend/.env`(没有就 `cp .env.example .env`),**至少配置以下三项**:

```dotenv
# === LLM（必填）===
APP_TOKEN=${YOUR_LLM_API_KEY}             # 例 MiniMax-M3 / 千问 / Claude
LLM_BASE_URL=https://api.minimaxi.com/v1   # OpenAI 兼容协议地址

# === Embedding（必填）===
EMBEDDING_BASE_URL=http://localhost:9999/v1
EMBEDDING_API_KEY=local                    # 本地服务不校验
EMBEDDING_MODEL=bge-m3

# === Web 搜索（必填）===
MCP_APP_ID=xxxxxxxxxxxxxxxxxxxxxxxx

# === 模型列表（前端下拉用）===
AVAILABLE_MODELS=[{"model_id":"MiniMax-M3","display_name":"MiniMax-M3","icon":"Zap","icon_color":"yellow-400"}]
```

### 3. 安装后端依赖

```bash
cd DeepResearch/backend
python -m venv .venv
.venv\Scripts\activate                  # Windows
pip install -e .
```

> ✅ `.venv` 推荐建在**项目根目录** (`D:\LLM leran\deepreseach\.venv`),`run_backend.bat` 默认从这个路径调 uvicorn。如果你建在 `backend/.venv/`,需要改 `run_backend.bat` 的 uvicorn 路径。

### 4. 初始化数据库

```bash
cd DeepResearch/backend
python -m agent.db.init_db
```

会创建 `users` / `user_threads` 两张表,并写入默认账号:

| 用户名 | 密码 |
|---|---|
| `zhangsan` | `zhangsan` |
| `lisi` | `lisi` |
| `youngboy` | `1537276835` |

### 5. 启动后端

**Windows**:
```cmd
cd DeepResearch\backend
run_backend.bat
```

**Linux/Mac**:
```bash
cd DeepResearch/backend
chmod +x run_backend.sh
./run_backend.sh
```

启动成功显示:
```
============================================================
  启动 DeepResearch 后端 (uvicorn)
  - API    http://127.0.0.1:8000
  - TASK_TIMEOUT_SECONDS=1800
============================================================
INFO:     Uvicorn running on http://127.0.0.1:8000
```

验证:`curl http://127.0.0.1:8000/api/models -X GET` 应返回 401(没 Cookie),表示服务活着。

### 6. 启动前端

**Windows**:
```cmd
cd DeepResearch\frontend
run_frontend.bat
```

启动成功显示:
```
VITE v6.4.3  ready in 621 ms

  → Local:   http://localhost:5173/app/
  → Network: http://192.168.x.x:5173/app/
```

### 7. 登录使用

浏览器访问 `http://localhost:5173/app/`(或 `http://127.0.0.1:5173/app/`,二者等价),用 `zhangsan` / `zhangsan` 登录。

---

## 环境变量详解

| 变量 | 必填 | 默认值 | 说明 |
|---|---|---|---|
| `APP_TOKEN` | ✅ | - | LLM API Key |
| `LLM_BASE_URL` | ✅ | - | LLM 服务地址（OpenAI 兼容协议） |
| `EMBEDDING_API_KEY` | ✅ | - | Embedding Key（本地服务可填占位） |
| `EMBEDDING_BASE_URL` | ✅ | - | Embedding 服务 `/v1/embeddings` 地址 |
| `EMBEDDING_MODEL` | ✅ | - | Embedding 模型名（如 `bge-m3`） |
| `MCP_APP_ID` | ✅ | - | 阿里百炼 Web 搜索 MCP ID |
| `DASHSCOPE_API_KEY` | ❌ | 复用 `APP_TOKEN` | 单独配置可隔离搜索与 LLM 配额 |
| `DATABASE_URL` | ✅ | - | PostgreSQL 异步连接串 |
| `REDIS_URL` | ✅ | `redis://localhost:6379/0` | Redis 连接串 |
| `MILVUS_URI` | ❌ | `http://localhost:19530` | Milvus 地址 |
| `EMBEDDING_DIM` | ❌ | `1024` | 向量维度（必须与 embedding 模型输出一致） |
| `AVAILABLE_MODELS` | ❌ | - | JSON 数组，前端模型下拉显示用 |
| `WEB_SEARCH_MAX_QPS` | ❌ | `12` | Web 搜索限速（QPS） |
| `KB_LIFECYCLE_MODE` | ❌ | `freshness` | 知识库生命周期模式：`off`/`inform`/`freshness`/`lifecycle` |
| `RERANKER_KB_ENABLED` | ❌ | `false` | 是否对 KB 检索结果做交叉精排 |
| `RERANKER_WEB_ENABLED` | ❌ | `false` | 是否对 Web 搜索结果做交叉精排 |
| `RERANKER_MODEL` | ❌ | `gte-rerank` | Rerank 模型 |
| `RERANKER_TOP_K` | ❌ | `5` | 精排后保留的文档数 |
| `NUMBER_OF_INITIAL_QUERIES` | ❌ | `2` | 首轮生成查询数 |
| `MAX_RESEARCH_LOOPS` | ❌ | `2` | Research 子图最大循环次数 |
| `LANGSMITH_API_KEY` | ❌ | - | LangSmith 追踪（可选） |
| **`TASK_TIMEOUT_SECONDS`** | ❌ | **`1800`** | 单任务总超时（秒,默认 30 分钟,覆盖完整链路) |

---

## API 文档

启动后端后,FastAPI Swagger UI 在 `http://127.0.0.1:8000/docs`。

自定义业务端点:

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/api/login` | 用户登录,返回 Cookie |
| POST | `/api/logout` | 登出 |
| GET  | `/api/whoami` | 查询当前登录态 |
| GET  | `/api/models` | 获取可用 LLM 模型列表 |
| POST | `/api/research` | 提交研究任务,返回 `{task_id, stream_url}` |
| GET  | `/api/research/{task_id}/stream` | SSE 流,接收研究进度事件 |

**POST /api/research** 请求体示例:

```json
{
  "messages": [
    {"type": "human", "content": "请帮我分析 LangChain 和 LangGraph 的区别"}
  ],
  "initial_search_query_count": 2,
  "max_research_loops": 2,
  "reasoning_model": "MiniMax-M3",
  "plan_status": "unconfirmed",
  "plan": ""
}
```

可选字段:
- `task_id`: 复用旧 task_id(同 LangGraph thread_id)。**重新生成计划时必须传空/不传**,详见 [核心设计决策 - 重新生成计划](#重新生成计划用新-task_id)。
- `plan`: 上次生成的计划文本(confirm 时必填)
- `plan_status`: `"unconfirmed"`(首次或重新生成) / `"confirmed"`(需求确认)

---

## 完整用户流程

```
1. 浏览器访问 http://localhost:5173/app/
2. 登录(zhangsan / zhangsan)
3. 输入研究问题,点"探索"按钮
4. 后端返回 task_id + SSE 连接
5. LLM 生成研究计划 → SSE 推送 generate_plan 事件
6. 计划评估 → 进度不足 → 推 task_paused
7. 前端显示计划 + PlanActionBar(底部双按钮)
8. 用户在底部"补充信息"输入框填反馈(如 "1-A, 2-是, 3-技术+监管, 4-同意默认, 5-A")
9. 点"重新生成计划"
   → 前端清空 taskIdRef,后端生成新 task_id
   → LLM 基于"原问题 + 反馈"生成新计划(进度从 30% 推 60-80%)
   → SSE 推送 generate_plan + task_paused
10. (可选) 继续循环步骤 8-9,直到进度推到 95-100%
11. 点"需求确认"按钮
    → 前端用当前 taskIdRef + planStatus="confirmed"
    → 后端走 confirm_plan 节点 → 检测到"需求确认" → fresh_level="medium"
    → 进入 Research 子图(查询→搜索→反思 循环)
    → 进入 Writer 子图(大纲→草稿→Critic 评审→引用润色)
    → 推 finalize_answer 事件(完整报告 markdown)
12. 前端 SSE 收到 → 显示报告
```

单任务完整耗时: **5-15 分钟**(取决于 effort 设置和模型响应速度)。

---

## 核心设计决策

### 重新生成计划用新 task_id

**问题**:LangGraph checkpointer 持久化 state 到 Redis (key=`langgraph:checkpoint:<task_id>`)。如果前端"重新生成计划"复用同一个 `task_id`,LangGraph 会从 checkpointer 加载旧 state,LLM 看到的还是旧 plan + 反馈,输出内容跟旧 plan 几乎一样,用户感觉"返回了"。

**解决**:前端 `useResearchStream.ts` 在 `submit()` 里加了判断 — 当 `extra?.planStatus === "unconfirmed"` 时,清空 `taskIdRef.current`,让后端生成新 task_id。新 task_id → 新 thread_id → 空 checkpointer state → LLM 看到全新 messages 列表 → 生成新 plan。

**优点**:进度条真的能从 30% 推到 70%、95%,内容真的变化。
**代价**:每次重新生成会创建新的 LangGraph checkpointer state(7 天 TTL,空间可忽略)。

### 抢占式取消机制

**场景**:用户发了一个研究任务,在 worker 跑的过程中,用户发了新问题。旧任务应该被打断,worker 立刻处理新任务,新请求不被老任务阻塞。

**实现**:`task_queue.py` 用两个全局标志位:
- `_current_running_task_id`: 当前 worker 在跑的 task_id
- `_cancel_current_task`: 抢占标志

`enqueue_task` 入队前,如果当前 worker 在跑别的 task 且新 task_id 不同,设 `_cancel_current_task=True` + 推一条 cancelled 事件到老 SSE。worker 的 astream 循环顶端检查这个 flag,看到就 break。

### TASK_TIMEOUT_SECONDS=1800 兜底

`task_queue.py` 的 astream 循环顶端检查任务起点时间,超过 30 分钟(默认)就强制 break + 推 error 事件。防止 LLM 死循环 / 网络卡死导致单个任务占用 worker 永远不释放。

`run_backend.bat` 默认 `set TASK_TIMEOUT_SECONDS=1800`。如要更短(比如测试用),可 `set TASK_TIMEOUT_SECONDS=300` 后启动。

### React 19 + Radix 锁定 1.2.2

**问题**:React 18.3.1 + Radix UI Slot 在某些 race condition 下会触发 `removeChild: not a child of this node` 错误(点"需求确认"按钮触发)。

**解决**:React 升到 19.0.0,`@radix-ui/react-slot` 锁定到 `1.2.2`(不带 caret,避免被自动升到 1.3.x 触发新 bug)。`@sentry/react` 整包删除(与本项目无关,且会引入额外 race)。详见 [故障排查 - removeChild 错误](#removechild-错误前端-race)。

### LangGraph 改用子图架构 + subgraphs=True

主图包含 3 个节点:`generate_plan` / `confirm_plan` / `research`(子图) / `write`(子图)。astream 时启用 `subgraphs=True` 穿透子图边界,前端能看到子图内部节点(generate_queries / web_search / reflection / outline / draft / polish 等)的事件。

### human-in-the-loop 的 Plan 阶段

`prompts.py` 的 `plan_instructions` 实现了 **5 步澄清循环**:
1. 解构与模板映射(把模糊语言映射到五大关键要素)
2. 模糊度评估与问题生成(生成选择题)
3. 智能默认项 + 结构化建议(主动提供默认值)
4. 迭代与可视化进度(进度条 + 待确认问题)
5. 锁定与最终确认(用户回复"需求确认"才进入研究)

含 **模式 A / B / C 判断**:
- 模式 A: 用户首次提问 → 输出初始 plan(30%)
- 模式 B: 用户回答了之前的待确认问题 → 整合进 plan + 提升进度 + 删除已回答的 + 只问未澄清的
- 模式 C: 用户补充新信息 → 整合 + 小幅推进

---

## 辅助工具

### 任务队列清理工具

如果前端报告"卡住"或多次提交后 worker 不再处理新任务,多半是 Redis Streams 里堆了挂账消息。双击运行:

```cmd
DeepResearch\backend\clear_tasks.bat
```

该脚本会:
1. 清空所有挂账任务(worker 已领但未 XACK 的)
2. 清空主队列里未消费的待办任务
3. 清空所有 SSE 事件流

**不动**:worker 进程、PostgreSQL 数据、Milvus 数据、LangGraph checkpoint。

### 端到端回归测试

```cmd
cd DeepResearch\backend
python e2e_test.py
```

覆盖完整流程(登录 → 发问题 → 等 plan → 需求确认 → 等研究报告 → 验证最终报告)。

---

## 已知问题与限制

### ⚠️ 重要:LLM 内容审核拦截

**现象**:提交模糊的研究问题(如"分析 AI"、"地缘政治"等)后,前端会先展示一个"待确认"的研究方向菜单(涵盖军事、台海、监管、竞争等)。**一旦用户点击"需求确认"或"重新生成计划",后端在执行 `_critique` 反思节点时会因为 LLM 内容审核返回 HTTP 422 而中断**。

**根因**:项目默认使用的 LLM(MiniMax-M3 等部分国产模型)内置敏感词审核。当 Plan 阶段生成的研究方向包含如下关键词时,下游 `_critique` 节点把 Plan 内容拼接到 prompt 里调 LLM,就会被内容审核拦截:

- 军事化 / AI 武器
- 台海 / 两岸议题
- 中美 AI 竞争 / 出口管制
- AI 安全风险(特定语境下)

错误日志示例:
```
ERROR | LLMUnexpectedError: Unclassified OpenAI error (HTTP 422):
'input new_sensitive (1026)'
```

**规避方法(三选一)**:

1. **改问非敏感主题**(最简单):技术对比、产品分析、电商、语言学等主题可正常跑通;
2. **换 LLM**:把 `LLM_BASE_URL` 换成 Claude / 千问官方 / GPT 等内容审核较宽松的供应商;
3. **改 Plan 模板**:编辑 `backend/src/agent/prompts.py` 的 `plan_instructions`,删除 E、F 类敏感方向选项,从源头降低触发概率。

### 单 worker 串行处理

后端任务队列使用 **Redis Streams + 单消费者**(`worker-1`)。所有研究任务串行执行,并发提交多个任务会排队,前一个完成才执行下一个。

- 研究类任务一般 5-15 分钟,**前端务必等 SSE `finalize_answer` 事件或 `error` 事件到达再判断任务结束**;
- 提交任务后不要重复点击按钮,否则会在队列里堆积;
- 如果想发新问题,**等老任务结束**或**主动 kill 老任务**(后续可加 cancel 按钮,目前是抢占式取消 — 但只能在新任务入队时打断老任务)。

### LLM 响应延迟与超时

每个研究任务涉及多次 LLM 调用(plan 生成 + 多轮 query/search/critique + outline/draft/polish),单任务可能耗时 5-15 分钟。默认 30 分钟总超时(`TASK_TIMEOUT_SECONDS=1800`),超时后会自动中断并推送 `error` 事件。

### LangGraph checkpoint 状态保留

每次研究任务的中间状态(消息历史、Plan 内容、已采集资料)通过 Redis checkpoint 持久化 7 天。如需复用上下文再次研究,提交时复用 `task_id` 即可。

### 前端 React 19 + 部分浏览器兼容

React 19 + Radix UI 1.2.2 已验证在以下浏览器稳定:Chrome / Edge(最新版)。Firefox / Safari 未测试,可能需要微调。

---

## 故障排查

### "Shutting down remote graphs" 后端自杀

**原因**:用了 `langgraph dev` 启动后端(老的开发服务器,跟我们的任务队列架构不兼容)。

**解决**:
- **改用 `run_backend.bat` 启动**(`uvicorn agent.app:app --host 127.0.0.1 --port 8000`)
- 不要跑 `langgraph dev`,那个工具在我们项目里有自杀 bug
- 旧的 langgraph dev 占用的 2024 端口被释放后,新的 uvicorn 8000 才能正常起来

### 前端打开后显示"无法连接后端"

**原因**:前端 vite proxy 没指到 8000。

**解决**:
- 确认 `frontend/vite.config.ts` 里 `server.proxy` 的 target 是 `http://127.0.0.1:8000`
- **重启 vite**(配置变更不通过 HMR 应用)
- 浏览器开无痕模式(避开旧的 React state 缓存)

### 端口被占用 / 启动失败

```powershell
# 1) 找出占用端口的进程
netstat -ano | findstr :8000

# 2) 杀掉它
taskkill /PID <那个PID> /F

# 3) 或者直接清干净所有 Python 进程(慎用,会杀掉别的项目)
Get-Process python* | Stop-Process -Force
```

### `removeChild` 错误(前端 race)

**原因**:React 18 + Radix UI 1.3.x 在某些并发场景下,React reconciler 跟 Radix 的内部 DOM 操作冲突。

**解决**:
- 确认 React 版本是 `^19.0.0`
- 确认 `@radix-ui/react-slot` 锁定到 `1.2.2`(package.json 里不能带 caret)
- 如果还有问题,清掉 `node_modules` + `package-lock.json` 重装

### 前端一直显示"处理中..."但不出结果

1. 打开后端日志看是否在打"LLM 调用"日志;
2. 用浏览器开发者工具看 SSE 连接是否断开;
3. 跑 `clear_tasks.bat` 清空队列再试;
4. 确认 `TASK_TIMEOUT_SECONDS` 没设成 0(否则立即超时)。

### PostgreSQL 连接失败

确认 `DATABASE_URL` 拼写正确(异步驱动用 `postgresql+asyncpg://`),且数据库 `deepresearch` 已创建。

### Milvus collection 维度不匹配

错误类似 `dimension mismatch: expected 1024, got 1536`。说明 `EMBEDDING_DIM` 与 embedding 模型输出维度不一致。BGE-m3 = 1024,OpenAI `text-embedding-3-small` = 1536,需对应修改。

### 启动报错 `UnicodeDecodeError: 'gbk' codec can't decode`

**原因**:`.env` 含中文注释,Windows 默认 GBK 编码读文件失败。

**解决**:`run_backend.bat` 已设置 `PYTHONUTF8=1` 和 `PYTHONIOENCODING=utf-8`。直接运行该脚本即可。手动启动时也要加这两个环境变量。

### 后端启动后 `/api/models` 返回 401

说明 Redis 没启动,或 Cookie 没带。检查:
- `redis-cli ping` 返回 `PONG`;
- 前端登录后 Cookie 是否被浏览器拦截(`127.0.0.1` 与 `localhost` 在 Chrome 下视为不同源)。

---

## 开发与调试

### 关键文件速查

| 改什么 | 改哪里 |
|---|---|
| LLM prompt | `backend/src/agent/prompts.py` |
| 主图逻辑(Plan→Research→Writer) | `backend/src/agent/graph.py` |
| 任务队列 + SSE + 抢占式取消 | `backend/src/agent/task_queue.py` |
| Research 子图(查询/搜索/反思) | `backend/src/agent/sub_agents/` |
| Writer 子图(大纲/草稿/Critic/润色) | `backend/src/agent/sub_agents/` |
| 前端 SSE 通道 + 状态管理 | `frontend/src/lib/useResearchStream.ts` |
| 前端 UI 组件 | `frontend/src/components/` |
| vite 代理配置 | `frontend/vite.config.ts` |
| 后端启动脚本 | `backend/run_backend.bat` |

### 查看 LangGraph 图结构

不通过 langgraph dev,可以读 `backend/src/agent/graph.py` 里的 `build_graph()` 看节点编排。

或者读 `backend/langgraph.json`(仅声明入口,不实际启动)。

### 调整节点超时

研究类节点(特别是 `_web_search` 和 `_critique`)单次 LLM 调用可能耗时 30-60s。后端已对 `since_last > 30s` 打印 warning 日志,可据此定位慢节点。

### 启用 Reranker 精排

默认关闭。如启用需在 `.env` 设置:

```dotenv
RERANKER_KB_ENABLED=true
RERANKER_WEB_ENABLED=true
RERANKER_MODEL=gte-rerank
```

需保证 LLM 供应商支持 gte-rerank 或自行部署等效模型。

### 关闭 LangSmith 追踪

如不需要 LangSmith 监控,在 `.env` 注释 `LANGSMITH_API_KEY` 即可。`run_backend.bat` 已默认禁用。

### 跑评测脚本

```cmd
run_eval.bat
```

评测报告输出到 `backend/eval_report_<时间戳>.json`。

---

## License

MIT