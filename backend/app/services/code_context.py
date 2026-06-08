"""Read relevant source code from a cloned repo within a character budget.

Used by the architecture features (OpenAPI, dependency map, sequence diagrams,
impact analysis) to feed the right slices of code to the LLM without blowing
the context window.
"""
from __future__ import annotations

import re
from pathlib import Path

from app.services.repo_analyzer import EXT_LANG, IGNORE_DIRS

CODE_EXTS = set(EXT_LANG.keys()) | {".xml", ".json", ".properties", ".toml", ".env"}

# Files whose names hint they define HTTP endpoints / API surface.
ENDPOINT_NAME_HINTS = re.compile(
    r"(controller|route|router|resource|handler|endpoint|api|view|service|rest)",
    re.IGNORECASE,
)

# Content signals that an HTTP endpoint is declared, across many frameworks.
ENDPOINT_CONTENT_HINTS = re.compile(
    r"(@RestController|@RequestMapping|@GetMapping|@PostMapping|@PutMapping|"
    r"@DeleteMapping|@PatchMapping|@Path\b|@GET\b|@POST\b|"  # JVM (Spring/JAX-RS)
    r"app\.(get|post|put|delete|patch)\(|@app\.(route|get|post)|"  # JS/Express/Flask
    r"router\.(get|post|put|delete|patch)\(|"  # Express router
    r"\[Http(Get|Post|Put|Delete|Patch)\]|MapControllers|"  # .NET
    r"def\s+\w+\(.*request|FastAPI\(|APIRouter\(|"  # Python
    r"<servlet>|<servlet-mapping>|@WebServlet|"  # JSP/Servlet
    r"http\.HandleFunc|gin\.|echo\.|mux\.)",  # Go
    re.IGNORECASE,
)

# Dependency / integration signals (DBs, queues, external services, http clients).
DEPENDENCY_CONTENT_HINTS = re.compile(
    r"(jdbc:|mongodb://|redis://|amqp://|kafka|rabbitmq|"
    r"DataSource|@FeignClient|RestTemplate|WebClient|HttpClient|"
    r"axios|fetch\(|requests\.(get|post)|httpx\.|"
    r"createConnection|psycopg2|sqlalchemy|mongoose|"
    r"sqs|sns|s3|dynamodb|grpc|ConnectionString)",
    re.IGNORECASE,
)


def iter_source_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if any(part in IGNORE_DIRS for part in path.parts):
            continue
        if path.suffix.lower() not in CODE_EXTS:
            continue
        try:
            if path.stat().st_size > 200_000:
                continue
        except OSError:
            continue
        files.append(path)
    return files


def _read_text(path: Path, max_chars: int) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="ignore")[:max_chars]
    except Exception:
        return ""


def _rel(root: Path, path: Path) -> str:
    return str(path.relative_to(root)).replace("\\", "/")


def _format_files(root: Path, files: list[Path], per_file_chars: int, budget: int) -> str:
    chunks: list[str] = []
    used = 0
    for path in files:
        text = _read_text(path, per_file_chars)
        if not text.strip():
            continue
        header = f"\n===== FILE: {_rel(root, path)} =====\n"
        block = header + text
        if used + len(block) > budget:
            break
        chunks.append(block)
        used += len(block)
    return "".join(chunks)


def find_endpoint_files(root: Path, limit: int = 30) -> list[Path]:
    """Return files most likely to declare HTTP endpoints, best-first."""
    scored: list[tuple[int, Path]] = []
    for path in iter_source_files(root):
        score = 0
        if ENDPOINT_NAME_HINTS.search(path.name):
            score += 2
        text = _read_text(path, 20_000)
        if ENDPOINT_CONTENT_HINTS.search(text):
            score += 5
        if score:
            scored.append((score, path))
    scored.sort(key=lambda s: s[0], reverse=True)
    return [p for _, p in scored[:limit]]


def find_dependency_files(root: Path, limit: int = 30) -> list[Path]:
    """Return files referencing external services / data stores / clients."""
    result: list[Path] = []
    # Config files first - richest source of dependency info.
    config_names = {
        "application.yml",
        "application.yaml",
        "application.properties",
        "docker-compose.yml",
        "docker-compose.yaml",
        ".env",
        "appsettings.json",
    }
    for path in iter_source_files(root):
        if path.name.lower() in config_names:
            result.append(path)
    for path in iter_source_files(root):
        if path in result:
            continue
        text = _read_text(path, 20_000)
        if DEPENDENCY_CONTENT_HINTS.search(text):
            result.append(path)
        if len(result) >= limit:
            break
    return result[:limit]


def gather_endpoint_context(root: Path, budget: int = 45_000) -> str:
    files = find_endpoint_files(root)
    if not files:
        files = iter_source_files(root)[:20]
    return _format_files(root, files, per_file_chars=4_000, budget=budget)


def gather_dependency_context(root: Path, budget: int = 40_000) -> str:
    files = find_dependency_files(root)
    if not files:
        files = iter_source_files(root)[:20]
    return _format_files(root, files, per_file_chars=3_500, budget=budget)


def gather_flow_context(root: Path, flow: str, budget: int = 45_000) -> str:
    """Gather files relevant to a described flow/endpoint using keyword scoring."""
    terms = [t.lower() for t in re.findall(r"[A-Za-z0-9_]{3,}", flow)]
    scored: list[tuple[int, Path]] = []
    for path in iter_source_files(root):
        text = _read_text(path, 15_000)
        low = text.lower()
        score = sum(low.count(t) for t in terms)
        if ENDPOINT_NAME_HINTS.search(path.name):
            score += 2
        name_low = path.name.lower()
        score += sum(2 for t in terms if t in name_low)
        if score:
            scored.append((score, path))
    scored.sort(key=lambda s: s[0], reverse=True)
    files = [p for _, p in scored[:15]] or find_endpoint_files(root)[:10]
    return _format_files(root, files, per_file_chars=4_000, budget=budget)


def grep_references(root: Path, symbol: str, limit: int = 40) -> list[dict]:
    """Find files (and matching line numbers) that reference a symbol."""
    pattern = re.compile(re.escape(symbol), re.IGNORECASE)
    results: list[dict] = []
    for path in iter_source_files(root):
        text = _read_text(path, 60_000)
        if symbol.lower() not in text.lower():
            continue
        lines = []
        for i, line in enumerate(text.splitlines(), start=1):
            if pattern.search(line):
                lines.append({"line": i, "text": line.strip()[:200]})
            if len(lines) >= 8:
                break
        if lines:
            results.append({"file": _rel(root, path), "matches": lines})
        if len(results) >= limit:
            break
    return results


def gather_impact_context(root: Path, target: str, budget: int = 45_000) -> tuple[str, list[dict]]:
    """Gather the target file plus its referencing files for impact analysis."""
    refs = grep_references(root, target)
    files: list[Path] = []
    seen: set[str] = set()

    # Include an exact-path match first if target looks like a file path.
    candidate = root / target
    if candidate.exists() and candidate.is_file():
        files.append(candidate)
        seen.add(_rel(root, candidate))

    for ref in refs:
        rel = ref["file"]
        if rel in seen:
            continue
        files.append(root / rel)
        seen.add(rel)
        if len(files) >= 15:
            break

    context = _format_files(root, files, per_file_chars=3_500, budget=budget)
    return context, refs
