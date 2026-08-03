"""FastAPI application entry point."""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import get_settings
from .db import init_db
from .generation_queue import generation_queue
from .routes import auth, generate, projects


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    generation_queue.start()
    yield


app = FastAPI(title="Atoms Demo API", version="1.0.0", lifespan=lifespan)

settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(generate.router)


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "mock_llm": settings.use_mock_llm, "model": settings.anthropic_model}
