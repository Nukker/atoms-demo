"""Project routes: list, create, get (with messages), delete. All owner-scoped."""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from .. import models
from ..deps import get_current_user

router = APIRouter(prefix="/api/projects", tags=["projects"])


class CreateProject(BaseModel):
    title: Optional[str] = Field(default=None, max_length=60)


@router.get("")
def list_projects(current_user: dict = Depends(get_current_user)) -> list[dict]:
    return models.list_projects(current_user["id"])


@router.post("", status_code=status.HTTP_201_CREATED)
def create_project(body: CreateProject, current_user: dict = Depends(get_current_user)) -> dict:
    title = (body.title or "").strip() or "未命名应用"
    project = models.create_project(current_user["id"], title[:60])
    return {"project": project}


@router.get("/{project_id}")
def get_project(project_id: int, current_user: dict = Depends(get_current_user)) -> dict:
    project = models.get_project(project_id, current_user["id"])
    if not project:
        # 404 (not 403) so we don't leak existence of other users' projects.
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="项目不存在")
    messages = models.list_messages(project_id)
    return {"project": project, "messages": messages}


@router.delete("/{project_id}")
def delete_project(project_id: int, current_user: dict = Depends(get_current_user)) -> dict:
    ok = models.delete_project(project_id, current_user["id"])
    if not ok:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="项目不存在")
    return {"ok": True}
