"""Architecture Copilot services.

Turns a cloned repo into architecture artifacts: an OpenAPI spec, a service
dependency map, sequence diagrams, and change-impact analysis. Each uses the
LLM over carefully gathered code context, with deterministic fallbacks so the
features degrade gracefully without an LLM.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from app.services import code_context as cc
from app.services.diagram import _extract_mermaid
from app.services.llm import chat_completion, simple_completion


def _extract_json(text: str) -> Any:
    """Pull the first JSON object/array out of an LLM response."""
    fenced = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL)
    candidate = fenced.group(1).strip() if fenced else text.strip()
    start = min(
        [i for i in (candidate.find("{"), candidate.find("[")) if i != -1] or [0]
    )
    candidate = candidate[start:]
    # Trim trailing prose after the JSON closes.
    for end in range(len(candidate), 0, -1):
        snippet = candidate[:end]
        try:
            return json.loads(snippet)
        except json.JSONDecodeError:
            continue
    raise ValueError("No JSON found in response")


# --------------------------------------------------------------------------- #
# OpenAPI spec
# --------------------------------------------------------------------------- #
EXISTING_SPEC_NAMES = [
    "openapi.json",
    "openapi.yaml",
    "openapi.yml",
    "swagger.json",
    "swagger.yaml",
    "swagger.yml",
    "api-docs.json",
]

OPENAPI_SYSTEM = """You are an API analyst. Given source code that defines HTTP endpoints,
produce a valid OpenAPI 3.0 specification as JSON.

Rules:
- Infer paths, HTTP methods, path/query params, request bodies and responses from the code.
- Include an 'info' object with a sensible title and version.
- Output ONLY a single JSON object (the OpenAPI document). No prose, no markdown fences.
- If you cannot determine details, make reasonable, clearly-typed assumptions.
"""


def _find_existing_spec(root: Path) -> dict | None:
    for path in root.rglob("*"):
        if any(part in cc.IGNORE_DIRS for part in path.parts):
            continue
        if path.is_file() and path.name.lower() in EXISTING_SPEC_NAMES:
            try:
                text = path.read_text(encoding="utf-8", errors="ignore")
                if path.suffix.lower() == ".json":
                    spec = json.loads(text)
                else:
                    import yaml  # type: ignore

                    spec = yaml.safe_load(text)
                if isinstance(spec, dict) and ("openapi" in spec or "swagger" in spec):
                    return {"spec": spec, "rel": cc._rel(root, path)}
            except Exception:
                continue
    return None


def _summarize_endpoints(spec: dict) -> list[dict]:
    endpoints: list[dict] = []
    for path, methods in (spec.get("paths") or {}).items():
        if not isinstance(methods, dict):
            continue
        for method, op in methods.items():
            if method.lower() not in {"get", "post", "put", "delete", "patch", "options", "head"}:
                continue
            summary = ""
            if isinstance(op, dict):
                summary = op.get("summary") or op.get("operationId") or ""
            endpoints.append({"method": method.upper(), "path": path, "summary": summary})
    return endpoints


def generate_openapi(analysis: dict[str, Any]) -> dict[str, Any]:
    root = Path(analysis["path"])

    existing = _find_existing_spec(root)
    if existing:
        spec = existing["spec"]
        return {
            "source": f"existing ({existing['rel']})",
            "spec": spec,
            "endpoints": _summarize_endpoints(spec),
            "title": (spec.get("info") or {}).get("title", analysis.get("name")),
        }

    context = cc.gather_endpoint_context(root)
    if not context.strip():
        return {
            "source": "none",
            "spec": {},
            "endpoints": [],
            "error": "No HTTP endpoints were detected in this repository.",
        }

    try:
        raw = simple_completion(OPENAPI_SYSTEM, context[:48_000], temperature=0.1)
        spec = _extract_json(raw)
        if not isinstance(spec, dict):
            raise ValueError("spec not an object")
        spec.setdefault("openapi", "3.0.0")
        spec.setdefault("info", {"title": analysis.get("name", "API"), "version": "1.0.0"})
        return {
            "source": "generated",
            "spec": spec,
            "endpoints": _summarize_endpoints(spec),
            "title": (spec.get("info") or {}).get("title", analysis.get("name")),
        }
    except Exception as exc:  # noqa: BLE001
        return {
            "source": "error",
            "spec": {},
            "endpoints": [],
            "error": f"Could not generate spec: {exc}",
        }


# --------------------------------------------------------------------------- #
# Service dependency map
# --------------------------------------------------------------------------- #
DEPENDENCY_SYSTEM = """You are a software architect. Given source/config code, produce a
Mermaid 'flowchart LR' showing this service and its external dependencies:
databases, caches, message brokers/queues, third-party APIs, and other internal
services it calls.

Rules:
- Output ONLY a mermaid code block.
- Node IDs without spaces (camelCase); readable labels in brackets.
- Put the analyzed service as the central node.
- Use subgraphs to group data stores, messaging, and external services.
- Label edges with the interaction (e.g. "reads/writes", "publishes", "REST").
"""


def generate_dependency_map(analysis: dict[str, Any]) -> dict[str, Any]:
    root = Path(analysis["path"])
    context = cc.gather_dependency_context(root)
    meta = {
        "name": analysis.get("name"),
        "frameworks": analysis.get("frameworks"),
        "manifests": analysis.get("manifests"),
    }
    prompt = f"Service metadata:\n{json.dumps(meta)}\n\nCode/config:\n{context[:42_000]}"
    try:
        raw = simple_completion(DEPENDENCY_SYSTEM, prompt, temperature=0.1)
        mermaid = _extract_mermaid(raw)
        if "-->" in mermaid or "---" in mermaid:
            return {"mermaid": mermaid, "name": analysis.get("name")}
    except Exception:
        pass
    name = analysis.get("name", "service")
    return {
        "mermaid": f'flowchart LR\n    svc["{name}"]\n    db[("Database")]\n    svc -->|"reads/writes"| db',
        "name": name,
    }


# --------------------------------------------------------------------------- #
# Sequence diagram
# --------------------------------------------------------------------------- #
SEQUENCE_SYSTEM = """You are a software architect. Given source code and a described flow,
produce a Mermaid 'sequenceDiagram' showing the runtime interaction between
participants (client, controllers, services, repositories, external systems).

Rules:
- Output ONLY a mermaid code block starting with 'sequenceDiagram'.
- Use clear participant names (no spaces in aliases).
- Show requests, responses, and key async/events. Keep it to the described flow.
"""


def generate_sequence_diagram(analysis: dict[str, Any], flow: str) -> dict[str, Any]:
    root = Path(analysis["path"])
    context = cc.gather_flow_context(root, flow)
    prompt = f"Flow to diagram: {flow}\n\nRelevant code:\n{context[:42_000]}"
    try:
        raw = simple_completion(SEQUENCE_SYSTEM, prompt, temperature=0.1)
        mermaid = _extract_mermaid(raw)
        if "sequenceDiagram" not in mermaid:
            mermaid = "sequenceDiagram\n" + mermaid
        return {"mermaid": mermaid, "flow": flow}
    except Exception:
        return {
            "mermaid": (
                "sequenceDiagram\n"
                "    participant Client\n"
                "    participant Service\n"
                f"    Client->>Service: {flow}\n"
                "    Service-->>Client: response"
            ),
            "flow": flow,
        }


# --------------------------------------------------------------------------- #
# Impact analysis
# --------------------------------------------------------------------------- #
IMPACT_SYSTEM = """You are a senior engineer performing change-impact analysis.
Given a change target (a file, class, function or endpoint) and the code that
references it, assess the blast radius of changing it.

Return ONLY a JSON object with this shape:
{
  "summary": "short paragraph on what this is and what changing it affects",
  "risk": "low" | "medium" | "high",
  "affected_components": ["file or module names directly affected"],
  "downstream_services": ["services/systems indirectly affected, if any"],
  "suggested_tests": ["specific tests to run/add"],
  "notes": ["important caveats"]
}
"""


def analyze_impact(analysis: dict[str, Any], target: str) -> dict[str, Any]:
    root = Path(analysis["path"])
    context, refs = cc.gather_impact_context(root, target)

    base = {
        "target": target,
        "references": refs,
        "reference_count": sum(len(r["matches"]) for r in refs),
        "files_referencing": len(refs),
    }

    if not context.strip() and not refs:
        base.update(
            {
                "summary": f"No references to '{target}' were found in the repository.",
                "risk": "unknown",
                "affected_components": [],
                "downstream_services": [],
                "suggested_tests": [],
                "notes": ["Verify the target name/path is correct."],
            }
        )
        return base

    prompt = (
        f"Change target: {target}\n\n"
        f"Files referencing it:\n{json.dumps([r['file'] for r in refs])}\n\n"
        f"Relevant code:\n{context[:40_000]}"
    )
    try:
        raw = simple_completion(IMPACT_SYSTEM, prompt, temperature=0.1)
        data = _extract_json(raw)
        if isinstance(data, dict):
            base.update(
                {
                    "summary": data.get("summary", ""),
                    "risk": data.get("risk", "medium"),
                    "affected_components": data.get("affected_components", [])
                    or [r["file"] for r in refs[:10]],
                    "downstream_services": data.get("downstream_services", []),
                    "suggested_tests": data.get("suggested_tests", []),
                    "notes": data.get("notes", []),
                }
            )
            return base
    except Exception:
        pass

    base.update(
        {
            "summary": f"'{target}' is referenced by {len(refs)} file(s). Review them before changing it.",
            "risk": "medium" if refs else "low",
            "affected_components": [r["file"] for r in refs[:10]],
            "downstream_services": [],
            "suggested_tests": [],
            "notes": ["LLM analysis unavailable; showing static references."],
        }
    )
    return base
