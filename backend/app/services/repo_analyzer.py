"""Clone a git repository and extract a structured analysis of it."""
from __future__ import annotations

import json
import os
import re
import shutil
import stat
from pathlib import Path
from typing import Any

from git import GitCommandError, Repo

from app.config import get_settings

# Map file extensions to human-readable languages.
EXT_LANG = {
    ".py": "Python",
    ".js": "JavaScript",
    ".jsx": "JavaScript (React)",
    ".ts": "TypeScript",
    ".tsx": "TypeScript (React)",
    ".java": "Java",
    ".jsp": "JSP",
    ".jspx": "JSP",
    ".tag": "JSP",
    ".go": "Go",
    ".rb": "Ruby",
    ".php": "PHP",
    ".cs": "C#",
    ".vb": "VB.NET",
    ".cpp": "C++",
    ".cc": "C++",
    ".cxx": "C++",
    ".hpp": "C++ Header",
    ".c": "C",
    ".h": "C/C++ Header",
    ".m": "Objective-C",
    ".mm": "Objective-C++",
    ".cbl": "COBOL",
    ".cob": "COBOL",
    ".cpy": "COBOL",
    ".rs": "Rust",
    ".kt": "Kotlin",
    ".kts": "Kotlin",
    ".swift": "Swift",
    ".scala": "Scala",
    ".groovy": "Groovy",
    ".gradle": "Gradle",
    ".dart": "Dart",
    ".ex": "Elixir",
    ".exs": "Elixir",
    ".erl": "Erlang",
    ".clj": "Clojure",
    ".pl": "Perl",
    ".pm": "Perl",
    ".lua": "Lua",
    ".r": "R",
    ".jl": "Julia",
    ".hs": "Haskell",
    ".f": "Fortran",
    ".f90": "Fortran",
    ".for": "Fortran",
    ".asm": "Assembly",
    ".s": "Assembly",
    ".sh": "Shell",
    ".bat": "Batch",
    ".ps1": "PowerShell",
    ".sql": "SQL",
    ".proto": "Protobuf",
    ".tf": "Terraform",
    ".html": "HTML",
    ".css": "CSS",
    ".scss": "SCSS",
    ".vue": "Vue",
    ".svelte": "Svelte",
    ".yml": "YAML",
    ".yaml": "YAML",
}

# Files that signal a particular framework / tooling.
MANIFESTS = [
    "package.json",
    "requirements.txt",
    "pyproject.toml",
    "Pipfile",
    "pom.xml",
    "build.gradle",
    "settings.gradle",
    "build.xml",
    "ivy.xml",
    "go.mod",
    "Gemfile",
    "composer.json",
    "Cargo.toml",
    "Makefile",
    "CMakeLists.txt",
    "configure.ac",
    "mix.exs",
    "build.sbt",
    "pubspec.yaml",
    "Dockerfile",
    "docker-compose.yml",
    "web.xml",
    "application.yml",
    "application.properties",
]

IGNORE_DIRS = {
    ".git",
    "node_modules",
    "venv",
    ".venv",
    "__pycache__",
    "dist",
    "build",
    ".next",
    "target",
    ".idea",
    ".vscode",
    "vendor",
}


def _safe_dir_name(url: str) -> str:
    name = url.rstrip("/").split("/")[-1]
    name = re.sub(r"\.git$", "", name)
    name = re.sub(r"[^A-Za-z0-9_.-]", "_", name)
    return name or "repo"


def _on_rm_error(func, path, _exc_info):
    """Make read-only files (e.g. git pack files on Windows) deletable."""
    try:
        os.chmod(path, stat.S_IWRITE)
        func(path)
    except Exception:
        pass


def clone_repo(url: str) -> Path:
    """Clone (or refresh) a repo into the repos directory. Returns its path."""
    settings = get_settings()
    dest = settings.repos_path / _safe_dir_name(url)
    if dest.exists():
        shutil.rmtree(dest, onerror=_on_rm_error)
    try:
        Repo.clone_from(url, dest, depth=1)
    except GitCommandError as exc:
        raise RuntimeError(f"Failed to clone repository: {exc.stderr or exc}") from exc
    return dest


def _build_tree(root: Path, max_depth: int = 3) -> list[str]:
    lines: list[str] = []

    def walk(path: Path, prefix: str, depth: int) -> None:
        if depth > max_depth:
            return
        entries = sorted(
            [p for p in path.iterdir() if p.name not in IGNORE_DIRS],
            key=lambda p: (p.is_file(), p.name.lower()),
        )
        for entry in entries[:40]:
            marker = "/" if entry.is_dir() else ""
            lines.append(f"{prefix}{entry.name}{marker}")
            if entry.is_dir():
                walk(entry, prefix + "  ", depth + 1)

    walk(root, "", 1)
    return lines


def _read_dependencies(root: Path) -> dict[str, list[str]]:
    deps: dict[str, list[str]] = {}

    pkg = root / "package.json"
    if pkg.exists():
        try:
            data = json.loads(pkg.read_text(encoding="utf-8"))
            combined = {**data.get("dependencies", {}), **data.get("devDependencies", {})}
            deps["npm"] = sorted(combined.keys())[:40]
        except Exception:
            pass

    req = root / "requirements.txt"
    if req.exists():
        try:
            lines = [
                re.split(r"[=<>~!\[]", ln.strip())[0]
                for ln in req.read_text(encoding="utf-8").splitlines()
                if ln.strip() and not ln.strip().startswith("#")
            ]
            deps["pip"] = [d for d in lines if d][:40]
        except Exception:
            pass

    pyproject = root / "pyproject.toml"
    if pyproject.exists() and "pip" not in deps:
        try:
            text = pyproject.read_text(encoding="utf-8")
            found = re.findall(r'"([A-Za-z0-9_.-]+)\s*[><=~]', text)
            if found:
                deps["pip"] = found[:40]
        except Exception:
            pass

    pom = root / "pom.xml"
    if pom.exists():
        try:
            text = pom.read_text(encoding="utf-8")
            arts = re.findall(r"<artifactId>([^<]+)</artifactId>", text)
            # Skip the project's own artifactId blocks heuristically by de-duping.
            deps["maven"] = sorted(set(arts))[:40]
        except Exception:
            pass

    for gradle in ("build.gradle", "build.gradle.kts"):
        gpath = root / gradle
        if gpath.exists():
            try:
                text = gpath.read_text(encoding="utf-8")
                arts = re.findall(r"['\"]([\w.-]+:[\w.-]+):", text)
                if arts:
                    deps.setdefault("gradle", sorted(set(arts))[:40])
            except Exception:
                pass

    gomod = root / "go.mod"
    if gomod.exists():
        try:
            text = gomod.read_text(encoding="utf-8")
            mods = re.findall(r"^\s*([\w./-]+)\s+v[\d.]", text, re.MULTILINE)
            deps["go"] = sorted(set(mods))[:40]
        except Exception:
            pass

    composer = root / "composer.json"
    if composer.exists():
        try:
            data = json.loads(composer.read_text(encoding="utf-8"))
            combined = {**data.get("require", {}), **data.get("require-dev", {})}
            deps["composer"] = sorted(combined.keys())[:40]
        except Exception:
            pass

    gemfile = root / "Gemfile"
    if gemfile.exists():
        try:
            gems = re.findall(r"gem\s+['\"]([\w.-]+)['\"]", gemfile.read_text(encoding="utf-8"))
            deps["gem"] = sorted(set(gems))[:40]
        except Exception:
            pass

    cargo = root / "Cargo.toml"
    if cargo.exists():
        try:
            text = cargo.read_text(encoding="utf-8")
            dep_block = re.search(r"\[dependencies\](.*?)(\n\[|\Z)", text, re.DOTALL)
            if dep_block:
                crates = re.findall(r"^\s*([\w-]+)\s*=", dep_block.group(1), re.MULTILINE)
                deps["cargo"] = sorted(set(crates))[:40]
        except Exception:
            pass

    return deps


def _has_files(root: Path, suffix: str, limit: int = 1) -> bool:
    count = 0
    for path in root.rglob(f"*{suffix}"):
        if any(part in IGNORE_DIRS for part in path.parts):
            continue
        count += 1
        if count >= limit:
            return True
    return False


def _detect_frameworks(root: Path, deps: dict[str, list[str]]) -> list[str]:
    frameworks: set[str] = set()
    npm = set(deps.get("npm", []))
    pip = set(deps.get("pip", []))
    maven = " ".join(deps.get("maven", []) + deps.get("gradle", [])).lower()
    composer = " ".join(deps.get("composer", [])).lower()
    gem = " ".join(deps.get("gem", [])).lower()

    has_jsp = _has_files(root, ".jsp")
    has_web_xml = any(root.rglob("web.xml"))

    signals = {
        # JS / TS
        "React": "react" in npm,
        "Next.js": "next" in npm,
        "Vue": "vue" in npm,
        "Svelte": "svelte" in npm,
        "Angular": any(p.startswith("@angular") for p in npm),
        "Express": "express" in npm,
        "NestJS": any(p.startswith("@nestjs") for p in npm),
        # Python
        "FastAPI": "fastapi" in pip,
        "Flask": "flask" in pip,
        "Django": "django" in pip,
        # JVM
        "Spring": "spring" in maven or "springframework" in maven or "spring-boot" in maven,
        "Quarkus": "quarkus" in maven,
        "Micronaut": "micronaut" in maven,
        "JSP/Servlet": has_jsp or has_web_xml,
        "Maven": (root / "pom.xml").exists(),
        "Gradle": (root / "build.gradle").exists() or (root / "build.gradle.kts").exists(),
        "Ant": (root / "build.xml").exists(),
        # .NET
        ".NET": _has_files(root, ".csproj") or _has_files(root, ".sln") or _has_files(root, ".vbproj"),
        # PHP / Ruby
        "Laravel": "laravel" in composer,
        "Symfony": "symfony" in composer,
        "Ruby on Rails": "rails" in gem,
        # C / C++
        "Make": (root / "Makefile").exists() or (root / "makefile").exists(),
        "CMake": (root / "CMakeLists.txt").exists(),
        "Autotools": (root / "configure.ac").exists() or (root / "configure").exists(),
        # Mobile / other
        "Flutter": (root / "pubspec.yaml").exists(),
        "Elixir/Phoenix": (root / "mix.exs").exists(),
        # Infra
        "Docker": (root / "Dockerfile").exists() or (root / "docker-compose.yml").exists(),
        "Kubernetes": any(root.rglob("*.yaml")) and (any(root.rglob("deployment.yaml")) or (root / "k8s").exists() or (root / "helm").exists()),
        "Terraform": _has_files(root, ".tf"),
    }
    for name, present in signals.items():
        if present:
            frameworks.add(name)
    return sorted(frameworks)


def _count_languages(root: Path) -> dict[str, int]:
    counts: dict[str, int] = {}
    for path in root.rglob("*"):
        if any(part in IGNORE_DIRS for part in path.parts):
            continue
        if path.is_file():
            lang = EXT_LANG.get(path.suffix.lower())
            if lang:
                counts[lang] = counts.get(lang, 0) + 1
    return dict(sorted(counts.items(), key=lambda kv: kv[1], reverse=True))


def _find_entry_points(root: Path) -> list[str]:
    candidates = [
        "main.py",
        "app.py",
        "manage.py",
        "wsgi.py",
        "asgi.py",
        "index.js",
        "server.js",
        "app.js",
        "main.go",
        "main.c",
        "src/main.c",
        "Program.cs",
        "Startup.cs",
        "src/main.ts",
        "src/index.ts",
        "src/index.tsx",
        "src/App.tsx",
    ]
    found = []
    for c in candidates:
        if (root / c).exists():
            found.append(c)
    # Java Spring Boot main class.
    for app_class in root.rglob("*Application.java"):
        if not any(part in IGNORE_DIRS for part in app_class.parts):
            found.append(str(app_class.relative_to(root)).replace("\\", "/"))
            break
    return found


def _read_readme(root: Path) -> str:
    for name in ["README.md", "README.rst", "README.txt", "readme.md"]:
        p = root / name
        if p.exists():
            try:
                return p.read_text(encoding="utf-8")[:4000]
            except Exception:
                return ""
    return ""


def analyze_repo(url: str, path: Path) -> dict[str, Any]:
    """Produce a structured analysis dict for a cloned repo."""
    deps = _read_dependencies(path)
    languages = _count_languages(path)
    manifests = [m for m in MANIFESTS if (path / m).exists()]
    return {
        "url": url,
        "name": path.name,
        "path": str(path),
        "languages": languages,
        "primary_language": next(iter(languages), "Unknown"),
        "frameworks": _detect_frameworks(path, deps),
        "dependencies": deps,
        "manifests": manifests,
        "entry_points": _find_entry_points(path),
        "top_level": sorted(
            [p.name + ("/" if p.is_dir() else "") for p in path.iterdir() if p.name not in IGNORE_DIRS]
        )[:40],
        "tree": _build_tree(path),
        "readme": _read_readme(path),
    }


def clone_and_analyze(url: str) -> dict[str, Any]:
    path = clone_repo(url)
    return analyze_repo(url, path)
