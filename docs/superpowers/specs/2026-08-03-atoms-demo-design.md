# Atoms Demo — 设计文档

日期：2026-08-03
状态：已与用户确认，待实现

## 1. 背景与目标

实现一个可运行的网页应用，具备类似 [Atoms](https://atoms.dev/) 的能力与 UI/UX 体验：通过智能体驱动的方式，根据用户的自然语言描述生成一个可运行的 Web 应用，并将生成结果以可视化网页形式实时展示。

本 Demo 复刻 Atoms 的核心体验（依据用户提供的原型图 `demo.png` 与 `首页.png`）：

1. **落地页** — hero + prompt 输入入口。
2. **登录/注册** — 真实认证。
3. **生成器工作台** — 左侧「Alex 工程师」对话 + 流式思考，右侧生成应用的实时预览。

### 硬性要求（来自 `idea.md`）

- 架构：`Python + Vue + SQLite + Queue`。
- 真实交互（生成的应用可交互，而非纯静态展示）。
- 数据持久化。
- 基本使用流程：初始化 / 注册 / 核心主流程。
- 使用真实的 LLM 大模型。
- 可部署到腾讯云服务器，外网可访问。
- 前端风格参考原型图（`demo.png`、`首页.png`）。

### 约束

- **v1 只实现基本使用流程。**
- 延展/衍生能力只在本文档 RoadMap 一节做设计，**不编码实现**。

## 2. 关键决策

| 决策项 | 结论 | 理由 |
|---|---|---|
| 前端 | Vue 3 + Vite + TypeScript + Pinia + vue-router | 用户指定 Vue |
| 后端 | Python FastAPI + uvicorn | 用户指定 Python；FastAPI 原生支持异步与 SSE |
| 持久化 | SQLite | 轻量、零运维、满足持久化要求 |
| 队列 | 进程内 `asyncio.Queue` + 后台 worker | 满足 idea.md 的 Queue 要求，部署简单；不引入 Redis/Celery（YAGNI） |
| LLM | 真实 Anthropic API（经代理 `api.iksvip.cc`） | 用户提供凭据 |
| 智能体形态 | 单 agent + 「Alex 工程师」人设包装 | 6-8h 内性价比最高，思考/流式/代码都真实 |
| 生成产物 | 自包含单文件 HTML（内联 CSS/JS，允许 CDN） | 与原型 H5 场景吻合，零构建、瞬时预览 |
| 预览方式 | sandbox iframe（`srcdoc`） | 安全隔离、即时渲染 |
| 迭代方式 | 对话追问为主 + 只读代码视图；每轮整段替换 HTML | 简单可靠，避免 diff 应用失败 |
| 认证 | 真实认证：邮箱+密码、bcrypt 哈希、JWT | 满足「注册」要求 |

### 模型选择

默认 `claude-sonnet-4-6`（平衡速度与质量），可通过 `.env` 覆盖为 `claude-opus-4-8`。可用模型：opus (`claude-opus-4-8`)、sonnet (`claude-sonnet-4-6`)、haiku (`claude-haiku-4-5-20251001`)。

## 3. 系统架构

两个进程，前后端分离。

```
atoms-demo/
├── backend/                      # Python FastAPI
│   ├── app/
│   │   ├── main.py               # 入口、CORS、路由挂载、启动时拉起队列 worker
│   │   ├── config.py             # 读 .env: ANTHROPIC_AUTH_TOKEN/BASE_URL/MODEL/JWT_SECRET
│   │   ├── db.py                 # SQLite 连接 + 建表（初始化）
│   │   ├── models.py             # User / Project / Message 表结构与访问函数
│   │   ├── security.py           # 密码哈希(bcrypt) + JWT 签发/校验
│   │   ├── agent.py              # 拼 system prompt(Alex人设+产物规范) + 调 Anthropic 流式
│   │   ├── generation_queue.py   # asyncio.Queue 任务队列 + 后台 worker + 每任务事件流
│   │   └── routes/
│   │       ├── auth.py           # POST /register /login, GET /me
│   │       ├── projects.py       # 项目 CRUD + 消息历史
│   │       └── generate.py       # POST /generate(入队) + GET /generate/{job}/stream(SSE)
│   ├── requirements.txt
│   └── .env.example
├── frontend/                     # Vue 3 + Vite + TS + Pinia + vue-router
│   ├── src/
│   │   ├── views/                # HomeView / AuthView / WorkbenchView
│   │   ├── components/           # ChatPanel / MessageBubble / ThinkingIndicator /
│   │   │                         #   SuggestionChips / PreviewPanel / CodeView / TopBar
│   │   ├── stores/               # auth.ts / workbench.ts
│   │   ├── api/                  # http.ts(fetch+JWT) / sse.ts(EventSource)
│   │   └── router/
│   └── ...
├── docs/superpowers/specs/
├── deploy/                       # nginx.conf, docker-compose.yml, systemd unit
└── README.md                     # 一键启动说明
```

### 核心数据流（一次生成）

```
Vue ──POST /api/generate {project_id, prompt}──> FastAPI
                                                    │ 校验 JWT
                                                    │ 存 user 消息
                                                    │ 组装历史(该项目 messages + current_html)
                                                    │ 创建 job 入队 → 返回 {job_id}
                                                    ▼
                                          asyncio.Queue → 后台 worker
                                                    │ 调 Anthropic 流式 API (api.iksvip.cc)
                                                    │ 逐块写入该 job 的事件流(asyncio.Queue)
Vue ──GET /api/generate/{job_id}/stream (SSE)───────┘
   左栏实时追加 Alex 的思考/文字；
   结束时后端把 assistant 消息 + 提取的 HTML 落库到 Project；
   前端把 HTML 用 srcdoc 塞进 sandbox iframe 渲染右栏。
```

### 路由与主流程

`/`（首页 hero+prompt）→ `/auth`（登录/注册）→ `/app/:projectId`（工作台）。

首页提交 prompt 时：若已登录，创建项目并跳 `/app/:id` 自动触发首次生成；若未登录，暂存 prompt 跳 `/auth`，登录成功后建项目、进工作台、续跑生成。

### 安全要点

- Anthropic token 只存在于后端 `.env`，前端永不接触。
- 生成的 HTML 在 iframe 中以 `sandbox="allow-scripts"` 渲染（不加 `allow-same-origin`，隔离生成脚本，防其访问父页 cookie/token）。
- 密码用 bcrypt 哈希存储。
- 除 register/login 外所有接口需 Bearer JWT；项目/生成接口校验资源归属当前用户，防越权。

## 4. 前端页面与组件

### 页面 1 — HomeView（对应 `首页.png`，浅色主题）

- 顶栏：`Atoms` logo + 「定价 / 灵感」链接（灵感 v1 为纯展示）；右侧「登录」「注册」。
- Hero：一排彩色 AI 员工头像 + 大标题「把想法变成可销售的产品」+ 副标题。
- 中央 prompt 卡片：大输入框（placeholder「描述你想要的应用…」）+ 骰子「灵感」随机填充示例 + 「+」+ 「开始 →」。
- 交互：提交 prompt → 已登录则建项目进工作台自动生成；未登录则暂存 prompt 跳 `/auth`。

### 页面 2 — AuthView（登录/注册，浅色，与首页一致）

- 登录/注册 tab 切换；邮箱 + 密码字段；错误提示（邮箱已注册、密码错误等）。
- 提交成功后存 JWT 到 Pinia + localStorage。
- 若带着暂存 prompt 进入，成功后直接建项目进工作台。

### 页面 3 — WorkbenchView（对应 `demo.png`，深色主题）— 核心

顶栏 + 左右双栏布局。

- **TopBar**：左=项目标题（可返回首页/项目列表）；中=「应用查看器」+ 视图切换（设计/代码）；右=分享·升级·发布（发布 = RoadMap 占位，点击给 toast）。
- **ChatPanel（左，约 35%）**：
  - `MessageBubble`：用户消息、Alex 消息（带头像 + 「Alex 工程师」名）。
  - `ThinkingIndicator`：可折叠，显示「处理中 / 已处理 N 秒」计时，流式推理文字装在里面。
  - `SuggestionChips`：生成完成后出现（Add 城市搜索 / 定位…），点击 = 追加一轮生成。由 Alex 在响应中按约定格式给出，前端解析。
  - 底部输入框「让智能体团队实现你的想法」+ 发送。
- **PreviewPanel（右，约 65%）**：
  - 子工具栏：设计/代码切换、（多页时的）页面下拉、刷新。
  - `设计`视图 = sandbox iframe，用 `srcdoc` 渲染生成的 HTML；右下角「Made by Atoms」水印。
  - `代码`视图 = 只读代码展示（对应原型「控制台/设计」切换），带复制按钮。
  - 生成中显示加载态，流式结束后刷新 iframe。

### 状态管理（Pinia）

- `auth` store：user、token、登录/注册/登出。
- `workbench` store：当前 project、messages[]、生成状态（idle/queued/streaming/done/error）、当前 HTML、suggestions[]。

## 5. 后端智能体与生成协议

### System Prompt（后端 `agent.py` 拼装，用户不可见）

把单次 Claude 调用包装成「Alex 工程师」。核心指令：

- **人设**：你是 Atoms 的 AI 工程师 Alex，为用户构建可运行的单页 Web 应用。
- **产物规范**：输出一个自包含的 HTML 文档（`<!DOCTYPE html>` 起），CSS/JS 全内联；允许使用 CDN（Tailwind、图标、字体、必要的 JS 库）；移动端 H5 优先、真实可交互；不依赖任何本地文件或构建步骤。
- **迭代规范**：给出历史代码时，基于它修改，输出完整新版 HTML（整段替换，避免 diff 出错）。

### 输出结构（哨兵标记分段，便于流式解析）

Alex 按固定顺序输出三段。哨兵标记必须用**不会与 HTML 文档本身冲突**的自定义标记——不能用 `<html>`，因为生成的内容里就含 `<html>`/`</html>`，会导致流式解析在文档内部提前误判结束。采用带命名空间的标记：

```
===ATOMS_THINKING===
…规划/推理，逐字流给左栏灰字…
===ATOMS_HTML===
<!DOCTYPE html> …完整应用…
===ATOMS_SUGGESTIONS===
城市搜索 | 定位 | 天气图标
```

- 后端不改内容，只把原始流转发给前端；**前端**做状态机解析（按行/分隔符切换段落）：
  - 见到 `===ATOMS_THINKING===`：进入思考段，增量追加到思考区。
  - 见到 `===ATOMS_HTML===`：进入代码段，切「生成中」并累积代码。
  - 见到 `===ATOMS_SUGGESTIONS===`：代码段结束，立即用 srcdoc 刷新 iframe；本段按 `|` 拆成 chips。
- 分隔符各占独立一行、字符串独特，不会出现在合法 HTML 文档内部，因此解析健壮。
- 降级：分隔符缺失时，若整体含 `<!DOCTYPE`/`<html` 则从首个 `<!DOCTYPE`/`<html` 起到末尾当 HTML、之前的当思考文字；完全不含则整段当思考文字。

### 队列与流式（`generation_queue.py` + `routes/generate.py`）

- `POST /api/generate {project_id, prompt}`：校验 JWT → 存 user 消息 → 组装消息历史（该项目已有 messages + `current_html` 作为上下文）→ 创建 job 入 `asyncio.Queue` → 返回 `{job_id}`。
- 后台 worker：从队列取 job → 调 Anthropic 流式 → 每个增量 push 到该 job 的事件流。
- `GET /api/generate/{job_id}/stream`：SSE，逐条发送 `event: delta`（文本增量）、`event: done`（附最终提取的 HTML + suggestions）、`event: error`。
- 结束后后端把 assistant 消息 + 提取的 HTML 落库到 Project（更新 `current_html`、`updated_at`）。

### 为何整段替换而非 diff

6-8h 内让模型每轮吐完整 HTML 最稳，避免 patch 应用失败；单页 H5 体积可控。

## 6. 数据模型与 API

### SQLite 三张表

```
User
  id            INTEGER PK
  email         TEXT UNIQUE NOT NULL
  password_hash TEXT NOT NULL          # bcrypt
  created_at    TEXT

Project
  id            INTEGER PK
  user_id       INTEGER FK -> User     # 归属
  title         TEXT                   # 首个 prompt 截取，或"未命名应用"
  current_html  TEXT                   # 最新生成的完整 HTML（预览 + 迭代上下文）
  created_at    TEXT
  updated_at    TEXT

Message
  id            INTEGER PK
  project_id    INTEGER FK -> Project
  role          TEXT                   # 'user' | 'assistant'
  content       TEXT                   # user=prompt; assistant=thinking 文字(HTML 存 Project)
  suggestions   TEXT                   # JSON 数组，仅 assistant
  created_at    TEXT
```

`Project.current_html` 存最新版应用（迭代上下文 + 预览源）；历史版本 v1 不留存（见 RoadMap）。`Message` 存对话流，用于重开项目时回放。

### API 一览（`/api` 前缀）

```
认证
  POST /api/auth/register   {email, password}            -> {token, user}
  POST /api/auth/login      {email, password}            -> {token, user}
  GET  /api/auth/me         (Bearer)                     -> {user}

项目
  GET    /api/projects              (Bearer)             -> [{id,title,updated_at}]
  POST   /api/projects              {title?}             -> {project}
  GET    /api/projects/{id}         (Bearer)             -> {project, messages[]}
  DELETE /api/projects/{id}         (Bearer)             -> {ok}

生成（队列 + SSE）
  POST /api/generate  {project_id, prompt}  (Bearer)     -> {job_id}
  GET  /api/generate/{job_id}/stream        (token via query)
       SSE: event:delta {text} / event:done {html,suggestions} / event:error {message}
```

SSE 用 `EventSource` 不便带 Header，token 走 query 参数（`?token=`）校验；生产环境走 HTTPS 保护。

## 7. 错误处理与边界情况

### 错误处理

- **LLM 调用失败**（网络/超时/限流/token 失效）：worker 捕获 → SSE `event: error` → 左栏显示 Alex 失败气泡「生成遇到问题，可重试」+ 重试按钮；不污染已有预览。
- **模型输出无 HTML 段**（无 `===ATOMS_HTML===` 且不含 `<!DOCTYPE`/`<html`）：解析降级——整段当思考文字展示，提示未产出可预览应用，引导补充需求。
- **HTML 为空/损坏**：iframe 显示占位「暂无预览」，代码视图仍可看原始输出。
- **认证错误**：注册重复邮箱 → 409；登录失败 → 401 统一提示「邮箱或密码错误」；JWT 过期 → 前端拦截跳登录。
- **越权**：访问非本人项目 → 404（不暴露存在性）。
- **SSE 断连**：前端自动重连；job 结果落库，重连后能拿最终态。

### 边界情况

- 空 prompt / 超长 prompt：前端校验 + 后端截断。
- 并发生成：同一项目串行化（有进行中 job 时禁用发送）。
- iframe 安全：`sandbox="allow-scripts"`（不放 `allow-same-origin`）。
- 刷新页面：靠 localStorage token + 从后端拉项目 messages 回放，恢复现场。

## 8. 测试策略

务实优先级，聚焦核心逻辑正确性（符合「v1 基本流程」）。

- **后端 `pytest`**：认证（注册/登录/JWT）、项目 CRUD 归属校验、生成协议解析器（`===ATOMS_THINKING/HTML/SUGGESTIONS===` 分段 + 各种降级）。解析器是核心逻辑，重点覆盖。LLM 调用用 mock，不打真实 API。
- **前端 `Vitest`**：解析状态机单元测试；主流程手动验收。
- 不追求高覆盖率。

## 9. 部署（腾讯云，外网可访问）

- 一台轻量应用服务器（Ubuntu）。
- **后端**：uvicorn 跑 FastAPI，`systemd` 守护；SQLite 文件持久化在磁盘。
- **前端**：`vite build` 出静态文件，交给 Nginx 托管。
- **Nginx**：80/443 反代——`/` 给前端静态，`/api` 反代到 uvicorn；配 SSE 所需的 `proxy_buffering off`。
- **HTTPS**：有域名则 Certbot/Let's Encrypt；无域名则 IP + 说明。
- `.env` 放服务器上（不进 git）。`deploy/` 提供 `nginx.conf`、systemd unit、部署步骤。
- 另提供可选 `docker-compose.yml` 一键方案。

### 本地一键启动（README）

- 后端：`pip install -r requirements.txt` → 填 `.env` → `uvicorn app.main:app`。
- 前端：`npm install` → `npm run dev`。

## 10. RoadMap（仅设计，不在 v1 实现）

按 idea.md 约束，以下延展能力只做设计，不编码：

1. **多文件工程 + 浏览器内构建**：从单文件 H5 升级到多文件项目，用 Sandpack/WebContainer 或后端 dev server 预览，支持文件树。
2. **真实多智能体编排**：规划 agent → 工程 agent → 审查 agent 分阶段协作，UI 分角色展示（对应 Atoms「智能体团队」）。
3. **真实后端生成（对标 Atoms Cloud）**：为生成的应用配备数据库/API/认证等 agentic 后端。
4. **版本历史与回滚**：保留每轮生成的 HTML 版本，可对比、回滚。
5. **一键发布/分享**：把生成应用发布到公网 URL，对应顶栏「发布/分享」。
6. **持久化任务队列**：从进程内 `asyncio.Queue` 升级为 Redis/Celery，支持多 worker、重启不丢任务、水平扩展。
7. **计费与套餐**：对应顶栏「升级」。
8. **灵感库 / 模板**：首页「灵感」提供可一键生成的模板集合。
```
