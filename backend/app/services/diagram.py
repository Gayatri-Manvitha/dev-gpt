"""Generate Mermaid architecture diagrams from a repo analysis.

Uses the LLM to turn the structured analysis into a clean Mermaid diagram,
with a deterministic fallback so the feature works even without the LLM.
"""
from __future__ import annotations

import json
import re
from typing import Any

from app.services.llm import simple_completion

DIAGRAM_SYSTEM = """You are a software architect. Given a JSON analysis of a code repository,
produce a single Mermaid 'flowchart TD' diagram describing its architecture:
layers, key modules/components, external services, and data stores.

Rules:
- Output ONLY a mermaid code block, nothing else.
- Use node IDs without spaces (camelCase). Put readable labels in brackets.
- Keep it to 8-16 nodes; group related parts with subgraphs.
- Reflect the actual frameworks, entry points and top-level folders provided.
"""


def _fallback_diagram(analysis: dict[str, Any]) -> str:
    name = analysis.get("name", "repo")
    frameworks = analysis.get("frameworks", [])
    folders = [f for f in analysis.get("top_level", []) if f.endswith("/")][:8]
    lines = ["flowchart TD", f'    app["{name}"]']
    if frameworks:
        for i, fw in enumerate(frameworks):
            lines.append(f'    fw{i}["{fw}"]')
            lines.append(f"    app --> fw{i}")
    for i, folder in enumerate(folders):
        fid = "mod" + re.sub(r"[^A-Za-z0-9]", "", folder)
        lines.append(f'    {fid}["{folder}"]')
        lines.append(f"    app --> {fid}")
    return "\n".join(lines)


def _extract_mermaid(text: str) -> str:
    match = re.search(r"```(?:mermaid)?\s*(.*?)```", text, re.DOTALL)
    code = match.group(1).strip() if match else text.strip()
    if not code.lower().startswith(("flowchart", "graph", "sequencediagram", "classdiagram")):
        code = "flowchart TD\n" + code
    return code


def generate_diagram(analysis: dict[str, Any]) -> str:
    """Return Mermaid source for the architecture of the analyzed repo."""
    compact = {
        "name": analysis.get("name"),
        "primary_language": analysis.get("primary_language"),
        "frameworks": analysis.get("frameworks"),
        "entry_points": analysis.get("entry_points"),
        "top_level": analysis.get("top_level"),
        "dependencies": {k: v[:15] for k, v in analysis.get("dependencies", {}).items()},
    }
    try:
        text = simple_completion(
            DIAGRAM_SYSTEM,
            json.dumps(compact, indent=2),
            temperature=0.1,
        )
        code = _extract_mermaid(text)
        if code and "-->" in code or "---" in code:
            return code
    except Exception:
        pass
    return _fallback_diagram(analysis)
