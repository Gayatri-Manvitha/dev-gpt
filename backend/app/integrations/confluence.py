"""Confluence integration: fetch business/functional documentation."""
from __future__ import annotations

from typing import Any

import httpx

from app.config import get_settings
from app.integrations.base import Adapter


class ConfluenceAdapter(Adapter):
    name = "confluence"

    def search(self, query: str) -> dict[str, Any]:  # pragma: no cover - interface
        raise NotImplementedError


class MockConfluenceAdapter(ConfluenceAdapter):
    is_mock = True

    def search(self, query: str) -> dict[str, Any]:
        q = query.strip() or "the service"
        return {
            "is_mock": True,
            "query": query,
            "results": [
                {
                    "title": f"Business Overview - {q}",
                    "space": "ENG",
                    "url": "https://confluence.example.com/display/ENG/Business-Overview",
                    "excerpt": (
                        f"{q} is a core platform service that handles customer "
                        "onboarding, account provisioning, and downstream event "
                        "publishing. It exposes REST APIs consumed by the web and "
                        "mobile apps and integrates with the billing and notification "
                        "domains."
                    ),
                },
                {
                    "title": f"Functional Requirements - {q}",
                    "space": "PRD",
                    "url": "https://confluence.example.com/display/PRD/Functional-Requirements",
                    "excerpt": (
                        "Key flows: 1) Create account 2) Validate KYC 3) Emit "
                        "'account.created' event 4) Trigger welcome notification. "
                        "SLAs: 99.9% availability, p95 < 300ms."
                    ),
                },
                {
                    "title": f"Runbook - {q}",
                    "space": "OPS",
                    "url": "https://confluence.example.com/display/OPS/Runbook",
                    "excerpt": (
                        "On-call escalation, common incidents, and the correlation-ID "
                        "based tracing strategy used across services."
                    ),
                },
            ],
        }


class RealConfluenceAdapter(ConfluenceAdapter):
    is_mock = False

    def __init__(self, base_url: str, email: str, token: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.auth = (email, token)

    def search(self, query: str) -> dict[str, Any]:
        url = f"{self.base_url}/wiki/rest/api/search"
        params = {"cql": f'text ~ "{query}"', "limit": 5}
        with httpx.Client(timeout=20) as client:
            resp = client.get(url, params=params, auth=self.auth)
            resp.raise_for_status()
            data = resp.json()
        results = []
        for item in data.get("results", []):
            content = item.get("content", {})
            results.append(
                {
                    "title": content.get("title", item.get("title", "")),
                    "space": content.get("space", {}).get("key", ""),
                    "url": f"{self.base_url}/wiki{item.get('url', '')}",
                    "excerpt": item.get("excerpt", ""),
                }
            )
        return {"is_mock": False, "query": query, "results": results}


def get_confluence() -> ConfluenceAdapter:
    s = get_settings()
    if not s.use_mocks and s.confluence_base_url and s.confluence_api_token:
        return RealConfluenceAdapter(
            s.confluence_base_url, s.confluence_email, s.confluence_api_token
        )
    return MockConfluenceAdapter()
