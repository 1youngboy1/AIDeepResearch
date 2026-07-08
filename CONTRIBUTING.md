# 贡献指南

感谢你有兴趣为 DeepResearch 做贡献! 🎉

## 行为准则

本项目采用 [Contributor Covenant](https://www.contributor-covenant.org/) 精神:

- 友善、包容、尊重
- 欢迎新人提问
- 关注社区利益,而非个人立场

## 我能贡献什么?

| 类型 | 说明 |
|---|---|
| 🐛 Bug 报告 | 在 Issues 里用 bug 模板提交 |
| 💡 功能建议 | 在 Issues 里用 feature 模板 |
| 🔧 修复 PR | 直接 fork → 改 → 提 PR |
| 📝 文档改进 | README / 代码注释 / 示例 |
| 🌍 翻译 | i18n(目前只有中文) |

## 开发流程

### 1. Fork & Clone

```bash
git clone https://github.com/<your-username>/DeepResearch.git
cd DeepResearch
```

### 2. 配置环境

```bash
# 后端
cd backend
python -m venv .venv && source .venv/bin/activate  # 或 .venv\Scripts\activate
pip install -e .

# 前端
cd ../frontend
npm install
```

**环境变量**:复制 `backend/.env.example` 为 `backend/.env`,填入你自己的 LLM / Embedding / Search API Key。

> ⚠️ **不要**在代码里硬编码任何 Key。

### 3. 启动开发服务器

```bash
# 后端
cd backend && run_backend.bat    # uvicorn :8000

# 前端(新终端)
cd frontend && run_frontend.bat  # vite :5173
```

### 4. 改代码 + 提 PR

- 保持 commit 信息清晰(参考下方的 commit 规范)
- 一个 PR 解决一个问题,不要混在一起
- 改动前端:`frontend/src/` 下相关组件
- 改动后端:`backend/src/agent/` 下相关文件
- 改动 Prompt:`backend/src/agent/prompts.py`(注意:改动会影响 LLM 行为)

### 5. 测试

```bash
# 后端测试
cd backend
python e2e_test.py

# 前端(可选)
cd frontend
npm run lint
npm run build  # 类型检查
```

## 代码风格

### 后端 (Python)

- Python 3.11+
- 4 空格缩进
- 函数/变量命名 `snake_case`
- 类命名 `PascalCase`
- 中文注释 OK,但标识符必须英文
- 避免过度抽象,先让功能跑通

### 前端 (TypeScript / React)

- TypeScript 严格模式
- 2 空格缩进
- 函数/变量命名 `camelCase`
- 组件命名 `PascalCase`
- 不要用 emoji 装饰代码
- 中文注释 OK,但标识符必须英文

## Commit 规范

```
<type>(<scope>): <subject>

<body>

<footer>
```

类型:
- `feat`: 新功能
- `fix`: Bug 修复
- `refactor`: 重构(既不是新功能也不是 bug 修复)
- `docs`: 文档
- `test`: 测试
- `chore`: 构建/工具/CI

示例:
```
feat(planner): 支持自定义进度条颜色

允许通过环境变量 PROGRESS_COLOR 定制 LLM 输出的需求清晰度进度条颜色。

Closes #123
```

## PR 检查清单

提交 PR 前请确认:

- [ ] 代码能跑通(至少手动测了一遍)
- [ ] 没有 hardcode 的 Key / 密码 / 内部 URL
- [ ] 没有引入新依赖(或在 PR 里说明)
- [ ] 改了 prompt 的话,在 PR 描述里说明对 LLM 行为的预期影响
- [ ] README / 文档有更新(如果有用户可见的改动)

## 报告 Bug

用 GitHub Issues 提 bug,需要包含:

- **复现步骤**
- **期望行为**
- **实际行为**
- **环境**(OS、Python 版本、Node 版本、关键依赖版本)
- **日志/截图**(脱敏!不要贴 API Key)

## 提功能建议

在 Issues 里说明:

- 解决了什么问题
- 你的方案
- 是否有替代方案
- 是否愿意自己实现

## 不接受的 PR

- 改动核心架构但没在 Issues 里讨论过
- 引入未在 Issues 里说明的依赖
- 改动了 LICENSE / 安全策略
- 包含 hardcode 的任何凭证

## 联系方式

- GitHub Issues: 主要沟通渠道
- Email: `<your-email@example.com>`

---

谢谢你的贡献!🙏