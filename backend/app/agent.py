"""Alex the Engineer agent: system prompt assembly + streaming Anthropic call.

Falls back to a local mock generator when no API token is configured, so the
app remains runnable end-to-end without credentials.
"""
from __future__ import annotations

import asyncio
import json
from typing import AsyncIterator, Optional

import httpx

from .config import get_settings

# Sentinels used to segment the model's streamed output. Namespaced so they
# never collide with the generated HTML document's own tags.
THINKING_MARK = "===ATOMS_THINKING==="
HTML_MARK = "===ATOMS_HTML==="
SUGGESTIONS_MARK = "===ATOMS_SUGGESTIONS==="

SYSTEM_PROMPT = f"""你是 Atoms 平台的 AI 工程师，名字叫「Alex」。你和一支智能体团队协作，\
根据用户的自然语言描述，为他们构建可运行、可交互的单页 Web 应用（H5 移动端优先）。

# 你的产物规范
- 输出一个**自包含的 HTML 文档**，从 `<!DOCTYPE html>` 开始，到 `</html>` 结束。
- 所有 CSS 和 JavaScript 必须**内联**在这个 HTML 文件里。
- 允许通过 CDN 引入库（如 Tailwind CDN、Google Fonts、图标库、必要的 JS 库）。
- 应用必须是**真实可交互**的，而不是静态占位图。移动端 H5 布局优先。
- 不依赖任何本地文件、构建步骤或后端接口。
- 视觉上现代、精致、配色协调，注重细节和动效。

# 迭代规范
- 如果对话历史里包含「当前应用的 HTML」，你要在它的基础上按用户的新要求修改。
- 每次都输出**完整的新版 HTML**（整段替换），不要输出 diff 或片段。

# 输出格式（严格遵守，用于流式解析）
你必须严格按以下三段顺序输出，每个分隔标记独占一行：

{THINKING_MARK}
（这里用中文，以第一人称简短说明你的规划和思路，就像工程师在边想边说。3-6 句话，自然口语，不要用 markdown 列表。）
{HTML_MARK}
<!DOCTYPE html>
（这里是完整的、自包含的 HTML 应用）
{SUGGESTIONS_MARK}
建议一 | 建议二 | 建议三
（这里给出 2-4 个后续可以添加的功能建议，用中文短语，用 ` | ` 分隔，方便用户一键继续迭代。）

不要在这三段之外输出任何多余内容。"""


def build_messages(history: list[dict], current_html: Optional[str], prompt: str) -> list[dict]:
    """Assemble the Anthropic-format message list from project context."""
    messages: list[dict] = []
    for msg in history:
        role = "assistant" if msg["role"] == "assistant" else "user"
        content = msg["content"]
        if role == "assistant" and not content:
            continue
        messages.append({"role": role, "content": content})

    user_content = prompt
    if current_html:
        user_content = (
            f"当前应用的 HTML 如下，请在它的基础上按我的新要求修改：\n\n"
            f"```html\n{current_html}\n```\n\n我的新要求：{prompt}"
        )
    messages.append({"role": "user", "content": user_content})
    return messages


async def stream_generation(
    history: list[dict],
    current_html: Optional[str],
    prompt: str,
) -> AsyncIterator[str]:
    """Yield raw text deltas from the model (or mock)."""
    settings = get_settings()
    if settings.use_mock_llm:
        async for chunk in _mock_stream(prompt, current_html):
            yield chunk
        return

    messages = build_messages(history, current_html, prompt)
    payload = {
        "model": settings.anthropic_model,
        "max_tokens": 8192,
        "system": SYSTEM_PROMPT,
        "messages": messages,
        "stream": True,
    }
    headers = {
        "x-api-key": settings.anthropic_auth_token,
        "authorization": f"Bearer {settings.anthropic_auth_token}",
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
    }
    url = f"{settings.anthropic_base_url}/v1/messages"

    timeout = httpx.Timeout(300.0, connect=30.0)
    async with httpx.AsyncClient(timeout=timeout) as client:
        async with client.stream("POST", url, json=payload, headers=headers) as resp:
            if resp.status_code != 200:
                body = await resp.aread()
                raise RuntimeError(
                    f"LLM API error {resp.status_code}: {body.decode('utf-8', 'ignore')[:500]}"
                )
            async for line in resp.aiter_lines():
                if not line or not line.startswith("data:"):
                    continue
                data = line[len("data:"):].strip()
                if not data or data == "[DONE]":
                    continue
                try:
                    event = json.loads(data)
                except json.JSONDecodeError:
                    continue
                if event.get("type") == "content_block_delta":
                    delta = event.get("delta", {})
                    text = delta.get("text", "")
                    if text:
                        yield text
                elif event.get("type") == "message_stop":
                    break


async def _mock_stream(prompt: str, current_html: Optional[str]) -> AsyncIterator[str]:
    """Deterministic offline fallback so the full flow works without a token."""
    verb = "更新" if current_html else "构建"
    thinking = (
        f"{THINKING_MARK}\n"
        f"收到需求「{prompt}」。我先评估一下，这个可以直接开工，不需要额外确认。"
        f"我打算做一个移动端优先的单页应用，用内联样式和一点 JavaScript 让它真实可交互。"
        f"现在开始{verb}页面。\n"
    )
    for piece in _chunks(thinking, 12):
        yield piece
        await asyncio.sleep(0.01)

    yield f"{HTML_MARK}\n"
    html = _mock_html(prompt)
    for piece in _chunks(html, 40):
        yield piece
        await asyncio.sleep(0.005)

    suggestions = f"\n{SUGGESTIONS_MARK}\n增加深色模式 | 添加数据持久化 | 优化移动端手势\n"
    for piece in _chunks(suggestions, 12):
        yield piece
        await asyncio.sleep(0.01)


def _chunks(text: str, size: int) -> list[str]:
    return [text[i : i + size] for i in range(0, len(text), size)]


def _mock_html(prompt: str) -> str:
    safe = prompt.replace("<", "&lt;").replace(">", "&gt;")
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Atoms Demo App</title>
<script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="min-h-screen bg-gradient-to-b from-indigo-500 to-purple-600 text-white font-sans">
  <div class="max-w-md mx-auto p-6">
    <header class="pt-10 pb-6 text-center">
      <h1 class="text-3xl font-bold">Atoms 生成的应用</h1>
      <p class="mt-2 text-indigo-100">需求：{safe}</p>
    </header>
    <div class="bg-white/10 backdrop-blur rounded-2xl p-6 shadow-xl">
      <p class="text-sm text-indigo-100 mb-4">这是一个离线 Mock 预览（未配置 API Token）。配置后可获得真实 AI 生成的应用。</p>
      <button id="btn" class="w-full py-3 rounded-xl bg-white text-indigo-600 font-semibold active:scale-95 transition">
        点我试试交互 (0)
      </button>
    </div>
  </div>
  <script>
    let n = 0;
    const btn = document.getElementById('btn');
    btn.addEventListener('click', () => {{
      n++;
      btn.textContent = '点我试试交互 (' + n + ')';
    }});
  </script>
</body>
</html>"""
