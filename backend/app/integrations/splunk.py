"""Splunk integration: fetch logs by correlation ID from a given index."""
from __future__ import annotations

import random
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx

from app.config import get_settings
from app.integrations.base import Adapter


class SplunkAdapter(Adapter):
    name = "splunk"

    def logs_by_correlation_id(
        self, correlation_id: str, index: str
    ) -> dict[str, Any]:  # pragma: no cover - interface
        raise NotImplementedError


class MockSplunkAdapter(SplunkAdapter):
    is_mock = True

    def logs_by_correlation_id(self, correlation_id: str, index: str) -> dict[str, Any]:
        base = datetime.now(timezone.utc) - timedelta(seconds=12)
        services = ["api-gateway", "account-service", "billing-service", "notification-service"]
        levels = ["INFO", "INFO", "INFO", "WARN", "ERROR"]
        events = [
            "Received request POST /v1/accounts",
            "Validating payload and KYC profile",
            "Publishing event account.created to kafka topic accounts.events",
            "Downstream billing call latency above threshold (320ms)",
            "Unhandled exception: NullPointerException at AccountMapper.map(line 42)",
        ]
        entries = []
        for i, (svc, lvl, evt) in enumerate(zip(services + ["account-service"], levels, events)):
            ts = (base + timedelta(seconds=i * 2.3)).isoformat()
            entries.append(
                {
                    "time": ts,
                    "level": lvl,
                    "service": svc,
                    "host": f"{svc}-{random.randint(1, 4)}",
                    "correlation_id": correlation_id,
                    "message": evt,
                }
            )
        return {
            "is_mock": True,
            "correlation_id": correlation_id,
            "index": index,
            "query": f'index={index} correlation_id="{correlation_id}"',
            "count": len(entries),
            "entries": entries,
        }


class RealSplunkAdapter(SplunkAdapter):
    is_mock = False

    def __init__(self, base_url: str, token: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.token = token

    def logs_by_correlation_id(self, correlation_id: str, index: str) -> dict[str, Any]:
        search = f'search index={index} correlation_id="{correlation_id}" | head 200'
        headers = {"Authorization": f"Bearer {self.token}"}
        with httpx.Client(timeout=60, verify=False) as client:
            resp = client.post(
                f"{self.base_url}/services/search/jobs/export",
                headers=headers,
                data={"search": search, "output_mode": "json", "earliest_time": "-24h"},
            )
            resp.raise_for_status()
            entries = []
            for line in resp.text.splitlines():
                if not line.strip():
                    continue
                try:
                    import json

                    row = json.loads(line)
                    res = row.get("result", {})
                    entries.append(
                        {
                            "time": res.get("_time", ""),
                            "level": res.get("level", ""),
                            "service": res.get("service", res.get("source", "")),
                            "host": res.get("host", ""),
                            "correlation_id": correlation_id,
                            "message": res.get("_raw", ""),
                        }
                    )
                except Exception:
                    continue
        return {
            "is_mock": False,
            "correlation_id": correlation_id,
            "index": index,
            "query": search,
            "count": len(entries),
            "entries": entries,
        }


def get_splunk() -> SplunkAdapter:
    s = get_settings()
    if not s.use_mocks and s.splunk_base_url and s.splunk_token:
        return RealSplunkAdapter(s.splunk_base_url, s.splunk_token)
    return MockSplunkAdapter()
