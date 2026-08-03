"""Data-access functions for users, projects, and messages."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from typing import Optional

from .db import db_cursor


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


# ---------------------------------------------------------------------------
# Users
# ---------------------------------------------------------------------------
def create_user(email: str, password_hash: str) -> dict:
    created_at = _now()
    with db_cursor() as cur:
        cur.execute(
            "INSERT INTO users (email, password_hash, created_at) VALUES (?, ?, ?)",
            (email, password_hash, created_at),
        )
        user_id = cur.lastrowid
    return {"id": user_id, "email": email, "created_at": created_at}


def get_user_by_email(email: str) -> Optional[sqlite3.Row]:
    with db_cursor() as cur:
        cur.execute("SELECT * FROM users WHERE email = ?", (email,))
        return cur.fetchone()


def get_user_by_id(user_id: int) -> Optional[sqlite3.Row]:
    with db_cursor() as cur:
        cur.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        return cur.fetchone()


# ---------------------------------------------------------------------------
# Projects
# ---------------------------------------------------------------------------
def create_project(user_id: int, title: str) -> dict:
    ts = _now()
    with db_cursor() as cur:
        cur.execute(
            """INSERT INTO projects (user_id, title, current_html, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?)""",
            (user_id, title, None, ts, ts),
        )
        project_id = cur.lastrowid
    return {
        "id": project_id,
        "user_id": user_id,
        "title": title,
        "current_html": None,
        "created_at": ts,
        "updated_at": ts,
    }


def list_projects(user_id: int) -> list[dict]:
    with db_cursor() as cur:
        cur.execute(
            """SELECT id, title, updated_at, created_at FROM projects
               WHERE user_id = ? ORDER BY updated_at DESC""",
            (user_id,),
        )
        return [dict(row) for row in cur.fetchall()]


def get_project(project_id: int, user_id: int) -> Optional[dict]:
    """Fetch a project scoped to its owner (returns None on missing/unauthorized)."""
    with db_cursor() as cur:
        cur.execute(
            "SELECT * FROM projects WHERE id = ? AND user_id = ?",
            (project_id, user_id),
        )
        row = cur.fetchone()
        return dict(row) if row else None


def update_project_html(project_id: int, current_html: str, title: Optional[str] = None) -> None:
    ts = _now()
    with db_cursor() as cur:
        if title is not None:
            cur.execute(
                "UPDATE projects SET current_html = ?, title = ?, updated_at = ? WHERE id = ?",
                (current_html, title, ts, project_id),
            )
        else:
            cur.execute(
                "UPDATE projects SET current_html = ?, updated_at = ? WHERE id = ?",
                (current_html, ts, project_id),
            )


def delete_project(project_id: int, user_id: int) -> bool:
    with db_cursor() as cur:
        cur.execute(
            "DELETE FROM projects WHERE id = ? AND user_id = ?", (project_id, user_id)
        )
        return cur.rowcount > 0


# ---------------------------------------------------------------------------
# Messages
# ---------------------------------------------------------------------------
def add_message(
    project_id: int,
    role: str,
    content: str,
    suggestions: Optional[list[str]] = None,
) -> dict:
    ts = _now()
    suggestions_json = json.dumps(suggestions, ensure_ascii=False) if suggestions else None
    with db_cursor() as cur:
        cur.execute(
            """INSERT INTO messages (project_id, role, content, suggestions, created_at)
               VALUES (?, ?, ?, ?, ?)""",
            (project_id, role, content, suggestions_json, ts),
        )
        message_id = cur.lastrowid
    return {
        "id": message_id,
        "project_id": project_id,
        "role": role,
        "content": content,
        "suggestions": suggestions or [],
        "created_at": ts,
    }


def list_messages(project_id: int) -> list[dict]:
    with db_cursor() as cur:
        cur.execute(
            "SELECT * FROM messages WHERE project_id = ? ORDER BY id ASC",
            (project_id,),
        )
        rows = cur.fetchall()
    result = []
    for row in rows:
        item = dict(row)
        item["suggestions"] = json.loads(item["suggestions"]) if item["suggestions"] else []
        result.append(item)
    return result
