"""Tool schemas and execution for the dev-gpt agent."""
from __future__ import annotations

from typing import Any

from app.integrations.confluence import get_confluence
from app.integrations.dynatrace import get_dynatrace
from app.integrations.splunk import get_splunk
from app.services.architecture import (
    analyze_impact,
    generate_dependency_map,
    generate_openapi,
    generate_sequence_diagram,
)
from app.services.diagram import generate_diagram
from app.services.repo_analyzer import clone_and_analyze
from app.store.sessions import Session

# OpenAI tool (function) schemas exposed to the model.
TOOL_SCHEMAS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "clone_and_analyze_repo",
            "description": (
                "Clone a git repository from a URL and analyze its structure, "
                "languages, frameworks, dependencies and entry points. Use this "
                "whenever the user provides a repo URL or asks to clone/analyze a repo."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {"type": "string", "description": "The git repository URL to clone."}
                },
                "required": ["url"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "generate_architecture_diagram",
            "description": (
                "Generate a Mermaid architecture diagram for the currently active "
                "(most recently analyzed) repository. Use when the user asks for an "
                "architecture diagram, design, or visual overview."
            ),
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "generate_openapi_spec",
            "description": (
                "Generate (or extract) an OpenAPI 3.0 specification for the active "
                "repository's HTTP endpoints. Use when the user asks for the OpenAPI/"
                "Swagger spec, API contract, or list of endpoints."
            ),
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "generate_service_dependency_map",
            "description": (
                "Generate a Mermaid service dependency map for the active repo showing "
                "databases, caches, message brokers, external APIs and other services it "
                "depends on. Use when the user asks about dependencies or integration points."
            ),
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "generate_sequence_diagram",
            "description": (
                "Generate a Mermaid sequence diagram for a described flow or endpoint in "
                "the active repo (e.g. 'user login', 'POST /accounts'). Use when the user "
                "asks how a flow works step-by-step or for a sequence diagram."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "flow": {
                        "type": "string",
                        "description": "The flow, use case, or endpoint to diagram.",
                    }
                },
                "required": ["flow"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "analyze_impact",
            "description": (
                "Perform change-impact analysis for a target file, class, function or "
                "endpoint in the active repo: what depends on it, blast radius, risk, and "
                "suggested tests. Use when the user asks 'what breaks if I change X' or "
                "about the impact of modifying something."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "target": {
                        "type": "string",
                        "description": "File path, class, function, or endpoint to analyze.",
                    }
                },
                "required": ["target"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "confluence_lookup",
            "description": (
                "Look up business functionality and documentation from Confluence. "
                "Use when the user asks about what a service/repo does from a business "
                "perspective, requirements, runbooks, or org documentation."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search query / topic."}
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_splunk_logs",
            "description": (
                "Fetch logs from Splunk for a given correlation ID within a specific "
                "index. Use when the user provides a correlation ID and (optionally) an index."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "correlation_id": {"type": "string", "description": "The correlation ID to trace."},
                    "index": {"type": "string", "description": "The Splunk index to search."},
                },
                "required": ["correlation_id", "index"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_dynatrace_health",
            "description": (
                "Get service health, open problems and key metrics from Dynatrace. "
                "Use when the user asks about performance, health, or incidents of a service."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "service": {"type": "string", "description": "Service / entity name."}
                },
                "required": ["service"],
            },
        },
    },
]


def execute_tool(name: str, args: dict[str, Any], session: Session) -> dict[str, Any]:
    """Run a tool and return a dict with a 'card' (for UI) and 'result' (for LLM)."""
    if name == "clone_and_analyze_repo":
        analysis = clone_and_analyze(args["url"])
        session.active_repo = analysis
        summary = {
            "name": analysis["name"],
            "url": analysis["url"],
            "primary_language": analysis["primary_language"],
            "languages": analysis["languages"],
            "frameworks": analysis["frameworks"],
            "entry_points": analysis["entry_points"],
            "dependencies": analysis["dependencies"],
            "top_level": analysis["top_level"],
        }
        return {
            "card": {"type": "repo", "data": summary, "tree": analysis["tree"]},
            "result": summary,
        }

    if name == "generate_architecture_diagram":
        if not session.active_repo:
            return {"card": None, "result": {"error": "No active repo. Clone one first."}}
        mermaid = generate_diagram(session.active_repo)
        return {
            "card": {"type": "diagram", "data": {"mermaid": mermaid, "name": session.active_repo["name"]}},
            "result": {"mermaid": mermaid},
        }

    if name == "generate_openapi_spec":
        if not session.active_repo:
            return {"card": None, "result": {"error": "No active repo. Clone one first."}}
        data = generate_openapi(session.active_repo)
        return {
            "card": {"type": "openapi", "data": data},
            "result": {
                "source": data.get("source"),
                "title": data.get("title"),
                "endpoints": data.get("endpoints", []),
                "error": data.get("error"),
            },
        }

    if name == "generate_service_dependency_map":
        if not session.active_repo:
            return {"card": None, "result": {"error": "No active repo. Clone one first."}}
        data = generate_dependency_map(session.active_repo)
        return {
            "card": {"type": "dependency", "data": data},
            "result": {"mermaid": data.get("mermaid")},
        }

    if name == "generate_sequence_diagram":
        if not session.active_repo:
            return {"card": None, "result": {"error": "No active repo. Clone one first."}}
        data = generate_sequence_diagram(session.active_repo, args.get("flow", ""))
        return {
            "card": {"type": "sequence", "data": data},
            "result": {"mermaid": data.get("mermaid"), "flow": data.get("flow")},
        }

    if name == "analyze_impact":
        if not session.active_repo:
            return {"card": None, "result": {"error": "No active repo. Clone one first."}}
        data = analyze_impact(session.active_repo, args.get("target", ""))
        return {
            "card": {"type": "impact", "data": data},
            "result": {
                "target": data.get("target"),
                "risk": data.get("risk"),
                "summary": data.get("summary"),
                "affected_components": data.get("affected_components", []),
                "downstream_services": data.get("downstream_services", []),
                "suggested_tests": data.get("suggested_tests", []),
                "files_referencing": data.get("files_referencing"),
            },
        }

    if name == "confluence_lookup":
        data = get_confluence().search(args["query"])
        return {"card": {"type": "confluence", "data": data}, "result": data}

    if name == "get_splunk_logs":
        data = get_splunk().logs_by_correlation_id(args["correlation_id"], args["index"])
        return {"card": {"type": "splunk", "data": data}, "result": data}

    if name == "get_dynatrace_health":
        data = get_dynatrace().service_health(args["service"])
        return {"card": {"type": "dynatrace", "data": data}, "result": data}

    return {"card": None, "result": {"error": f"Unknown tool: {name}"}}
