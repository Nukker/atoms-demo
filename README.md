# Atoms Demo

可测试链接：http://43.139.43.172/
一个智能体驱动的应用生成器，复刻 [Atoms](https://atoms.dev/) 的核心体验：用自然语言描述需求，AI 工程师「Alex」实时生成一个可运行、可交互的单页 Web 应用，并在右侧实时预览。

## 功能

- **落地页**：hero + prompt 输入入口（浅色主题，参考原型图 `原型图/首页.png`）。
- **登录 / 注册**：真实认证，邮箱 + 密码（bcrypt 哈希 + JWT）。
- **生成器工作台**（深色主题，参考 `原型图/demo.png`）：
  - 左栏 = 「Alex 工程师」对话 + 流式思考（可折叠、带计时）+ 完成后的建议 chips。
  - 右栏 = 生成应用的实时预览（sandbox iframe）+ 设计 / 代码视图切换。
- **真实 LLM**：通过 Anthropic 兼容代理调用真实模型生成；未配置 Token 时自动降级为本地 Mock，全流程仍可跑通。
- **队列 + 流式**：进程内 `asyncio.Queue` + 后台 worker，生成过程经 SSE 实时推送到前端。
- **持久化**：SQLite（用户 / 项目 / 消息三张表）。

## 技术栈

| 层 | 技术 |
|---|---|
| 前端 | Vue 3 + Vite + TypeScript + Pinia + vue-router |
| 后端 | Python + FastAPI + uvicorn |
| 持久化 | SQLite |
| 队列 | `asyncio.Queue` + 后台 worker |
| LLM | Anthropic Messages API（经代理），支持 opus / sonnet / haiku |

架构与设计细节见 `docs/superpowers/specs/2026-08-03-atoms-demo-design.md`。

## 本地一键启动

前置：Python 3.9+、Node 18+。

### 1. 后端

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# 编辑 .env，填入 ANTHROPIC_AUTH_TOKEN 使用真实生成；
# 留空则以 Mock 模式运行（无需 Token 也能体验完整流程）。

uvicorn app.main:app --reload --port 8000
```

后端启动后：`GET http://localhost:8000/api/health` 返回 `{"status":"ok", "mock_llm": ...}`。

### 2. 前端

```bash
cd frontend
npm install
npm run dev
```

打开 http://localhost:5173 。Vite 已配置把 `/api` 代理到 `localhost:8000`。

## 配置（`backend/.env`）

| 变量 | 说明 |
|---|---|
| `ANTHROPIC_BASE_URL` | Anthropic 兼容 API 地址（默认 `https://api.iksvip.cc`） |
| `ANTHROPIC_AUTH_TOKEN` | API Token；**留空 = Mock 模式** |
| `ANTHROPIC_MODEL` | `opus` / `sonnet` / `haiku`（默认 `sonnet`） |
| `JWT_SECRET` | JWT 签名密钥，生产环境务必修改 |
| `JWT_EXPIRE_HOURS` | Token 有效期（默认 168 小时） |
| `DATABASE_PATH` | SQLite 文件路径（默认 `atoms.db`） |
| `CORS_ORIGINS` | 允许的前端来源，逗号分隔 |

> Token 只存在于后端 `.env`（已 gitignore），前端永不接触。

## 测试

```bash
# 后端：认证、项目归属、生成协议解析器
cd backend && .venv/bin/python -m pytest

# 前端：流式解析状态机
cd frontend && npm test
```

## 生成协议

Alex 的输出用命名空间哨兵标记分三段，前端做增量状态机解析：

```
===ATOMS_THINKING===
（规划/推理，流式显示在左栏灰字）
===ATOMS_HTML===
<!DOCTYPE html> …完整的自包含应用…
===ATOMS_SUGGESTIONS===
建议一 | 建议二 | 建议三
```

标记独占一行且不会出现在合法 HTML 文档内部，因此流式解析健壮；缺失标记时有降级逻辑（详见设计文档）。

## 部署（腾讯云，外网可访问）

`deploy/` 提供两种方案。

### 方案 A：一键脚本（推荐，Nginx + systemd）

在**本地**仓库根目录执行（`macbook.pem` 密钥放在根目录，`backend/.env` 已填好 Token）：

```bash
./deploy/deploy.sh
```

脚本会：本地 `npm run build` → 确保服务器装好 python3/nginx/rsync → rsync 同步
`backend/` 和 `frontend/dist` → 在服务器上跑 `remote_provision.sh`（建 venv、装依赖、
写 systemd unit + nginx 站点、生成强 `JWT_SECRET`、启动并做健康检查）。

覆盖默认值：`SERVER_IP=x.x.x.x SSH_USER=root KEY=path/to/key.pem ./deploy/deploy.sh`。

> **腾讯云防火墙**：轻量服务器需在**控制台的「防火墙」规则**中放行 TCP 80（如上 HTTPS
> 再放行 443）。这与服务器内的 ufw 不同，脚本无法代为开启，否则外网访问不到。

部署后：`http://<你的IP>/`。服务器上常用命令：`journalctl -u atoms-demo -f`（后端日志）、
`systemctl restart atoms-demo`（重启后端）。有域名可 `sudo certbot --nginx -d 你的域名` 上 HTTPS。

### 方案 A（手动，可选）

1. 服务器安装 Python、Node、Nginx。
2. 拉代码到 `/var/www/atoms-demo`，按「本地启动」建后端 venv 并装依赖、`npm run build` 出前端 `dist/`。
3. 配 `backend/.env`（含真实 Token + 强 `JWT_SECRET`）。
4. `sudo cp deploy/atoms-demo.service /etc/systemd/system/ && sudo systemctl enable --now atoms-demo`。
5. `sudo cp deploy/nginx.conf /etc/nginx/sites-available/atoms-demo`（改 `server_name`）→ 软链到 `sites-enabled` → `sudo nginx -t && sudo systemctl reload nginx`。
6. 有域名可 `sudo certbot --nginx -d 你的域名` 上 HTTPS。

Nginx 已配置 `proxy_buffering off` 以支持 SSE 流式。

### 方案 B：Docker Compose

```bash
cp backend/.env.example backend/.env   # 填入 Token
docker compose -f deploy/docker-compose.yml up -d --build
```

前端 80 端口对外，SQLite 数据持久化在 `atoms-data` 卷。

## RoadMap（仅设计，v1 不实现）

多文件工程 + 浏览器内构建、真实多智能体编排、agentic 后端生成、版本历史与回滚、一键发布/分享、持久化任务队列（Redis/Celery）、计费套餐、灵感模板库。详见设计文档第 10 节。
