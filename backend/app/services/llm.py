"""Thin wrapper around the OpenAI client."""
from __future__ import annotations

from functools import lru_cache
from typing import Any

from openai import OpenAI

from app.config import get_settings


@lru_cache
def get_client() -> OpenAI:
    settings = get_settings()
    kwargs: dict[str, Any] = {"api_key": settings.openai_api_key or "sk-missing"}
    if settings.openai_base_url:
        kwargs["base_url"] = settings.openai_base_url
    return OpenAI(**kwargs)


def chat_completion(
    messages: list[dict[str, Any]],
    tools: list[dict[str, Any]] | None = None,
    temperature: float = 0.2,
) -> Any:
    settings = get_settings()
    client = get_client()
    kwargs: dict[str, Any] = {
        "model": settings.openai_model,
        "messages": messages,
        "temperature": temperature,
    }
    if tools:
        kwargs["tools"] = tools
        kwargs["tool_choice"] = "auto"
    return client.chat.completions.create(**kwargs)


def simple_completion(system: str, user: str, temperature: float = 0.2) -> str:
    """Convenience helper for single-shot summarization tasks."""
    resp = chat_completion(
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        temperature=temperature,
    )
    return resp.choices[0].message.content or ""
