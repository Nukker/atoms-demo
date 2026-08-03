"""Generation routes: enqueue a job (Bearer) + stream its events over SSE (token via query)."""
from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from .. import models
from ..deps import get_current_user
from ..generation_queue import STREAM_END, generation_queue
from ..security import decode_token

router = APIRouter(prefix="/api/generate", tags=["generate"])


class GenerateRequest(BaseModel):
    project_id: int
    prompt: str = Field(min_length=1, max_length=4000)


@router.post("", status_code=status.HTTP_202_ACCEPTED)
async def enqueue_generation(
    body: GenerateRequest, current_user: dict = Depends(get_current_user)
) -> dict:
    project = models.get_project(body.project_id, current_user["id"])
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="项目不存在")

    prompt = body.prompt.strip()
    if not prompt:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="需求不能为空")

    history = models.list_messages(body.project_id)
    is_first = project.get("current_html") in (None, "")

    # Persist the user's message before enqueueing.
    models.add_message(body.project_id, role="user", content=prompt)

    job_id = await generation_queue.enqueue(
        project_id=body.project_id,
        user_id=current_user["id"],
        prompt=prompt,
        history=history,
        current_html=project.get("current_html"),
        is_first=is_first,
    )
    return {"job_id": job_id}


def _sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


@router.get("/{job_id}/stream")
async def stream_generation_events(
    job_id: str, token: str = Query(...)
) -> StreamingResponse:
    # EventSource can't send Authorization headers, so auth rides in the query.
    payload = decode_token(token)
    if not payload:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="令牌无效")
    user_id = int(payload["sub"])

    job = generation_queue.get_job(job_id)
    if not job or job.user_id != user_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="任务不存在")

    async def event_generator():
        yield _sse("open", {"job_id": job_id})
        while True:
            item = await job.events.get()
            if item is STREAM_END:
                break
            yield _sse(item["event"], item["data"])

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # disable nginx buffering for SSE
        },
    )
