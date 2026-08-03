"""Authentication routes: register, login, me."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field

from .. import models
from ..deps import get_current_user
from ..security import create_token, hash_password, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])


class Credentials(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)


def _serialize(user_row) -> dict:
    return {"id": user_row["id"], "email": user_row["email"], "created_at": user_row["created_at"]}


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(body: Credentials) -> dict:
    existing = models.get_user_by_email(body.email)
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="该邮箱已注册")
    user = models.create_user(body.email, hash_password(body.password))
    token = create_token(user["id"], user["email"])
    return {"token": token, "user": user}


@router.post("/login")
def login(body: Credentials) -> dict:
    user = models.get_user_by_email(body.email)
    if not user or not verify_password(body.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="邮箱或密码错误"
        )
    token = create_token(user["id"], user["email"])
    return {"token": token, "user": _serialize(user)}


@router.get("/me")
def me(current_user: dict = Depends(get_current_user)) -> dict:
    return {"user": current_user}
