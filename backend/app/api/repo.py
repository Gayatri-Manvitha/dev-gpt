"""Direct repo endpoints (clone / analyze / diagram) usable outside the chat."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.services.architecture import (
    analyze_impact,
    generate_dependency_map,
    generate_openapi,
    generate_sequence_diagram,
)
from app.services.diagram import generate_diagram
from app.services.repo_analyzer import clone_and_analyze
from app.store.sessions import store

router = APIRouter(prefix="/api/repo", tags=["repo"])


def _require_repo(session_id: str):
    session = store.get(session_id)
    if not session or not session.active_repo:
        raise HTTPException(status_code=404, detail="No active repo for this session.")
    return session


class CloneRequest(BaseModel):
    session_id: str
    url: str


@router.post("/clone")
async def clone(req: CloneRequest) -> dict:
    try:
        analysis = clone_and_analyze(req.url)
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    session = store.get_or_create(req.session_id)
    session.active_repo = analysis
    return analysis


@router.get("/diagram/{session_id}")
async def diagram(session_id: str) -> dict:
    session = _require_repo(session_id)
    return {"mermaid": generate_diagram(session.active_repo)}


@router.get("/openapi/{session_id}")
async def openapi_spec(session_id: str) -> dict:
    session = _require_repo(session_id)
    return generate_openapi(session.active_repo)


@router.get("/dependencies/{session_id}")
async def dependency_map(session_id: str) -> dict:
    session = _require_repo(session_id)
    return generate_dependency_map(session.active_repo)


@router.get("/sequence/{session_id}")
async def sequence_diagram(session_id: str, flow: str) -> dict:
    session = _require_repo(session_id)
    return generate_sequence_diagram(session.active_repo, flow)


@router.get("/impact/{session_id}")
async def impact(session_id: str, target: str) -> dict:
    session = _require_repo(session_id)
    return analyze_impact(session.active_repo, target)
