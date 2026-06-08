"""dev-gpt FastAPI application entry point."""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import chat, repo
from app.config import get_settings

settings = get_settings()

app = FastAPI(title=settings.app_name, version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat.router)
app.include_router(repo.router)


@app.get("/api/health")
async def health() -> dict:
    return {
        "status": "ok",
        "app": settings.app_name,
        "use_mocks": settings.use_mocks,
        "openai_configured": bool(settings.openai_api_key),
        "integrations": {
            "confluence": "real" if (not settings.use_mocks and settings.confluence_base_url) else "mock",
            "splunk": "real" if (not settings.use_mocks and settings.splunk_base_url) else "mock",
            "dynatrace": "real" if (not settings.use_mocks and settings.dynatrace_base_url) else "mock",
        },
    }
