"""Chat endpoint that streams agent events over Server-Sent Events."""
from __future__ import annotations

import json
from collections.abc import AsyncIterator

from fastapi import APIRouter
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse

from app.agent.orchestrator import run_agent
from app.store.sessions import store

router = APIRouter(prefix="/api", tags=["chat"])


class ChatRequest(BaseModel):
    session_id: str
    message: str


@router.post("/chat")
async def chat(req: ChatRequest) -> EventSourceResponse:
    session = store.get_or_create(req.session_id)

    async def event_stream() -> AsyncIterator[dict[str, str]]:
        # run_agent is a sync generator; iterate and forward as SSE events.
        for event in run_agent(session, req.message):
            yield {"event": "message", "data": json.dumps(event)}
        yield {"event": "done", "data": "{}"}

    return EventSourceResponse(event_stream())


@router.get("/session/{session_id}")
async def get_session(session_id: str) -> dict:
    session = store.get(session_id)
    if not session:
        return {"session_id": session_id, "messages": [], "active_repo": None}
    return {
        "session_id": session.session_id,
        "messages": session.messages,
        "active_repo": (
            {
                "name": session.active_repo.get("name"),
                "url": session.active_repo.get("url"),
                "primary_language": session.active_repo.get("primary_language"),
            }
            if session.active_repo
            else None
        ),
    }
