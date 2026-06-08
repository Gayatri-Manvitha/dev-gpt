"""The agent loop: drives OpenAI tool-calling and yields SSE events."""
from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Any

from app.agent.tools import TOOL_SCHEMAS, execute_tool
from app.config import get_settings
from app.services.llm import chat_completion
from app.store.sessions import Session

SYSTEM_PROMPT = """You are dev-gpt, a friendly and capable developer assistant and
Architecture Copilot. You help engineers understand codebases (including legacy ones
written in Java/JSP, C/C++, COBOL, .NET and modern stacks) and operate services.

You can:
- Clone and analyze git repositories (structure, languages, frameworks, dependencies).
- Generate architecture diagrams (Mermaid) of the active repo.
- Generate or extract the OpenAPI 3.0 spec for the repo's HTTP endpoints.
- Generate a service dependency map (databases, queues, external/internal services).
- Generate sequence diagrams for a described flow or endpoint.
- Perform change-impact analysis for a file/class/function/endpoint (blast radius, risk).
- Explain a repo's business functionality using Confluence documentation.
- Fetch logs from Splunk by correlation ID within a given index.
- Report service health and incidents from Dynatrace.

Guidelines:
- Be proactive: when a user gives a repo URL, clone and analyze it, then offer the
  architecture diagram, OpenAPI spec, dependency map, and business context.
- Most architecture tools (diagram, OpenAPI, dependency map, sequence, impact) operate
  on the ACTIVE repo. If there is no active repo, ask the user to provide a repo URL first.
- For a sequence diagram, infer the flow from the user's request and pass it as 'flow'.
- For impact analysis, pass the file/class/function/endpoint the user named as 'target'.
- This is especially valuable for monolith-to-microservices work: highlight service
  boundaries, dependencies, and risky coupling when relevant.
- For Splunk you need a correlation_id and an index. If the index is missing, ask
  for it (or use the user's previously stated index from context).
- Keep responses concise, well-structured, and use markdown. After a tool runs,
  briefly summarize the key takeaways for the user (the raw data is shown as a card).
- Maintain context across turns using the active repo and prior messages.
"""

MAX_TOOL_ROUNDS = 5


def _build_messages(session: Session, user_message: str) -> list[dict[str, Any]]:
    messages: list[dict[str, Any]] = [{"role": "system", "content": SYSTEM_PROMPT}]
    if session.active_repo:
        messages.append(
            {
                "role": "system",
                "content": "Active repo context: "
                + json.dumps(
                    {
                        "name": session.active_repo.get("name"),
                        "primary_language": session.active_repo.get("primary_language"),
                        "frameworks": session.active_repo.get("frameworks"),
                    }
                ),
            }
        )
    # Replay prior conversation (text only).
    for m in session.messages[-12:]:
        if m["role"] in ("user", "assistant") and m.get("content"):
            messages.append({"role": m["role"], "content": m["content"]})
    messages.append({"role": "user", "content": user_message})
    return messages


def run_agent(session: Session, user_message: str) -> Iterator[dict[str, Any]]:
    """Yield events: {type: status|card|message|error, ...}."""
    settings = get_settings()
    session.add_message("user", user_message)

    if not settings.openai_api_key:
        msg = (
            "I'm not configured with an OpenAI API key yet. Add `OPENAI_API_KEY` to "
            "your `.env` and restart the backend. Meanwhile, integrations run in mock "
            "mode so the UI is fully explorable."
        )
        session.add_message("assistant", msg)
        yield {"type": "message", "content": msg}
        return

    messages = _build_messages(session, user_message)

    try:
        for _ in range(MAX_TOOL_ROUNDS):
            response = chat_completion(messages, tools=TOOL_SCHEMAS)
            choice = response.choices[0].message
            tool_calls = choice.tool_calls or []

            if not tool_calls:
                content = choice.content or ""
                session.add_message("assistant", content)
                yield {"type": "message", "content": content}
                return

            # Record the assistant's tool-call request.
            messages.append(
                {
                    "role": "assistant",
                    "content": choice.content or "",
                    "tool_calls": [
                        {
                            "id": tc.id,
                            "type": "function",
                            "function": {"name": tc.function.name, "arguments": tc.function.arguments},
                        }
                        for tc in tool_calls
                    ],
                }
            )

            for tc in tool_calls:
                name = tc.function.name
                try:
                    args = json.loads(tc.function.arguments or "{}")
                except json.JSONDecodeError:
                    args = {}

                yield {"type": "status", "tool": name, "args": args}

                outcome = execute_tool(name, args, session)
                if outcome.get("card"):
                    yield {"type": "card", "card": outcome["card"]}

                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": json.dumps(outcome["result"])[:8000],
                    }
                )

        # Safety: produce a final summary if we hit the round limit.
        final = chat_completion(messages)
        content = final.choices[0].message.content or "Done."
        session.add_message("assistant", content)
        yield {"type": "message", "content": content}

    except Exception as exc:  # noqa: BLE001
        err = f"Something went wrong: {exc}"
        session.add_message("assistant", err)
        yield {"type": "error", "content": err}
