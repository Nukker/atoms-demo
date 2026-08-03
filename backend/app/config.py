"""Application configuration loaded from environment / .env."""
from __future__ import annotations

import os
from functools import lru_cache

from dotenv import load_dotenv

load_dotenv()

# Map friendly aliases to concrete model IDs (per project memory).
MODEL_ALIASES = {
    "opus": "claude-opus-4-8",
    "sonnet": "claude-sonnet-4-6",
    "haiku": "claude-haiku-4-5-20251001",
}


def _resolve_model(value: str) -> str:
    value = (value or "").strip()
    return MODEL_ALIASES.get(value, value or MODEL_ALIASES["sonnet"])


class Settings:
    def __init__(self) -> None:
        self.anthropic_base_url: str = os.getenv(
            "ANTHROPIC_BASE_URL", "https://api.iksvip.cc"
        ).rstrip("/")
        self.anthropic_auth_token: str = os.getenv("ANTHROPIC_AUTH_TOKEN", "").strip()
        self.anthropic_model: str = _resolve_model(os.getenv("ANTHROPIC_MODEL", "sonnet"))

        self.jwt_secret: str = os.getenv("JWT_SECRET", "change-me-in-production")
        self.jwt_expire_hours: int = int(os.getenv("JWT_EXPIRE_HOURS", "168"))

        self.database_path: str = os.getenv("DATABASE_PATH", "atoms.db")

        origins = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
        self.cors_origins: list[str] = [o.strip() for o in origins.split(",") if o.strip()]

    @property
    def use_mock_llm(self) -> bool:
        """When no token is configured, generation falls back to a local mock."""
        return not self.anthropic_auth_token


@lru_cache
def get_settings() -> Settings:
    return Settings()
