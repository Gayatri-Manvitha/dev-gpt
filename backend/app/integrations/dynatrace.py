"""Dynatrace integration: service health, problems, and key metrics."""
from __future__ import annotations

from typing import Any

import httpx

from app.config import get_settings
from app.integrations.base import Adapter


class DynatraceAdapter(Adapter):
    name = "dynatrace"

    def service_health(self, service: str) -> dict[str, Any]:  # pragma: no cover
        raise NotImplementedError


class MockDynatraceAdapter(DynatraceAdapter):
    is_mock = True

    def service_health(self, service: str) -> dict[str, Any]:
        svc = service.strip() or "account-service"
        return {
            "is_mock": True,
            "service": svc,
            "health": "DEGRADED",
            "metrics": {
                "response_time_p95_ms": 312,
                "failure_rate_pct": 2.4,
                "requests_per_min": 1840,
                "cpu_pct": 67,
                "memory_pct": 73,
            },
            "problems": [
                {
                    "id": "PROBLEM-4F2A",
                    "title": "Response time degradation on billing dependency",
                    "severity": "PERFORMANCE",
                    "status": "OPEN",
                    "impact": "SERVICE",
                    "started": "12 minutes ago",
                },
            ],
            "dependencies": ["billing-service", "kafka", "postgres-accounts"],
        }


class RealDynatraceAdapter(DynatraceAdapter):
    is_mock = False

    def __init__(self, base_url: str, token: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.token = token

    def service_health(self, service: str) -> dict[str, Any]:
        headers = {"Authorization": f"Api-Token {self.token}"}
        with httpx.Client(timeout=30) as client:
            entities = client.get(
                f"{self.base_url}/api/v2/entities",
                headers=headers,
                params={
                    "entitySelector": f'type("SERVICE"),entityName.contains("{service}")',
                    "fields": "+properties",
                    "pageSize": 1,
                },
            )
            entities.raise_for_status()
            problems = client.get(
                f"{self.base_url}/api/v2/problems",
                headers=headers,
                params={"problemSelector": f'text("{service}")', "pageSize": 5},
            )
            problems.raise_for_status()
        ent = entities.json().get("entities", [])
        probs = problems.json().get("problems", [])
        return {
            "is_mock": False,
            "service": service,
            "health": "UNKNOWN" if not ent else "MONITORED",
            "metrics": {},
            "problems": [
                {
                    "id": p.get("displayId"),
                    "title": p.get("title"),
                    "severity": p.get("severityLevel"),
                    "status": p.get("status"),
                    "impact": p.get("impactLevel"),
                    "started": p.get("startTime"),
                }
                for p in probs
            ],
            "dependencies": [],
        }


def get_dynatrace() -> DynatraceAdapter:
    s = get_settings()
    if not s.use_mocks and s.dynatrace_base_url and s.dynatrace_api_token:
        return RealDynatraceAdapter(s.dynatrace_base_url, s.dynatrace_api_token)
    return MockDynatraceAdapter()
