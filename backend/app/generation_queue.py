"""In-process generation queue: asyncio.Queue + background worker + per-job event streams.

Satisfies the idea.md "Queue" requirement without external infra (Redis/Celery).
Each job has its own event stream (asyncio.Queue of SSE events) that the SSE
endpoint drains. On completion the worker persists the assistant message + HTML.
"""
from __future__ import annotations

import asyncio
import uuid
from dataclasses import dataclass, field
from typing import Optional

from . import models
from .agent import stream_generation
from .parser import parse_output


@dataclass
class Job:
    id: str
    project_id: int
    user_id: int
    prompt: str
    history: list[dict]
    current_html: Optional[str]
    is_first: bool
    events: asyncio.Queue = field(default_factory=asyncio.Queue)


# Sentinel pushed onto an event stream to signal "no more events".
_STREAM_END = object()


class GenerationQueue:
    def __init__(self) -> None:
        # The queue is created lazily in start() so it binds to the running
        # event loop (important for tests that spin up fresh loops).
        self._queue: Optional[asyncio.Queue[Job]] = None
        self._jobs: dict[str, Job] = {}
        self._worker_task: Optional[asyncio.Task] = None

    def start(self) -> None:
        self._queue = asyncio.Queue()
        self._worker_task = asyncio.create_task(self._worker())

    async def enqueue(
        self,
        project_id: int,
        user_id: int,
        prompt: str,
        history: list[dict],
        current_html: Optional[str],
        is_first: bool,
    ) -> str:
        job = Job(
            id=uuid.uuid4().hex,
            project_id=project_id,
            user_id=user_id,
            prompt=prompt,
            history=history,
            current_html=current_html,
            is_first=is_first,
        )
        self._jobs[job.id] = job
        assert self._queue is not None, "queue not started"
        await self._queue.put(job)
        return job.id

    def get_job(self, job_id: str) -> Optional[Job]:
        return self._jobs.get(job_id)

    async def _worker(self) -> None:
        while True:
            job = await self._queue.get()
            try:
                await self._run_job(job)
            except Exception as exc:  # noqa: BLE001 - surface any failure to the stream
                await job.events.put({"event": "error", "data": {"message": str(exc)}})
                await job.events.put(_STREAM_END)
            finally:
                self._queue.task_done()

    async def _run_job(self, job: Job) -> None:
        full_text = ""
        try:
            async for delta in stream_generation(job.history, job.current_html, job.prompt):
                full_text += delta
                await job.events.put({"event": "delta", "data": {"text": delta}})
        except Exception as exc:  # noqa: BLE001
            await job.events.put({"event": "error", "data": {"message": str(exc)}})
            await job.events.put(_STREAM_END)
            return

        parsed = parse_output(full_text)

        # Persist assistant message (thinking text) + generated HTML.
        models.add_message(
            job.project_id,
            role="assistant",
            content=parsed.thinking,
            suggestions=parsed.suggestions,
        )
        if parsed.html:
            title = None
            if job.is_first:
                title = job.prompt.strip()[:30] or "未命名应用"
            models.update_project_html(job.project_id, parsed.html, title=title)

        await job.events.put(
            {
                "event": "done",
                "data": {
                    "html": parsed.html,
                    "suggestions": parsed.suggestions,
                    "thinking": parsed.thinking,
                },
            }
        )
        await job.events.put(_STREAM_END)


# Singleton used by the app.
generation_queue = GenerationQueue()
STREAM_END = _STREAM_END
