# dev-gpt — Architecture Copilot & Developer Assistant

A context-aware developer assistant with a polished chat UI. Give it a repo URL and it
clones, analyzes, and diagrams the codebase, generates the OpenAPI spec, maps service
dependencies, draws sequence diagrams, and runs change-impact analysis. Ask about
business functionality and it pulls from Confluence; give it a correlation ID and an
index and it traces logs in Splunk; ask about a service and it reports health from
Dynatrace.

An OpenAI tool-calling agent decides which capability to invoke from natural language,
and keeps context across the conversation (e.g. the "active repo"). It's built for
real enterprise work — including legacy modernization (monolith to microservices) and
older stacks like Java/JSP, C/C++, COBOL and .NET.

## Features

### Architecture Copilot
- **Clone & analyze repos** — languages, frameworks, dependencies, entry points, file tree.
- **OpenAPI spec** — extracts an existing spec or generates an OpenAPI 3.0 document from
  the code's endpoints (Spring/JAX-RS, Express, Flask/FastAPI, .NET, Go, Servlet/JSP).
- **Architecture diagrams** — live-rendered Mermaid diagrams of the active repo.
- **Service dependency maps** — databases, caches, queues, external/internal services.
- **Sequence diagrams** — step-by-step runtime interaction for any described flow.
- **Change-impact analysis** — blast radius, risk, references, and suggested tests for a
  file/class/function/endpoint.
- **AI chat over architecture** — ask follow-up questions; context is retained.

### Ops & knowledge
- **Business context (Confluence)** — functional docs, requirements, runbooks.
- **Log tracing (Splunk)** — logs by correlation ID within a chosen index.
- **Service health (Dynatrace)** — health, open problems, key metrics.

### Language coverage
Detects 50+ languages including Python, JavaScript/TypeScript, Java, **JSP**, **C/C++**,
**COBOL**, C#/.NET, Go, Rust, Kotlin, Scala, Ruby, PHP, Swift, and more — plus framework
signals for Spring/Quarkus/Micronaut, JSP/Servlet, .NET, Rails, Laravel, Make/CMake,
Flutter, Terraform, Kubernetes, and others.

- **Mock-first** — all three enterprise integrations return realistic sample data out of
  the box, so the full experience works before you wire real credentials.

## Architecture

```
Next.js UI  ──SSE──>  FastAPI backend  ──>  OpenAI tool-calling agent
                                          ├─ Repo analyzer (git clone + parse)
                                          ├─ Diagram generator (Mermaid)
                                          ├─ Confluence adapter (mock/real)
                                          ├─ Splunk adapter (mock/real)
                                          └─ Dynatrace adapter (mock/real)
```

- **Backend**: Python 3.10, FastAPI, OpenAI SDK, GitPython, SSE streaming. See [backend/app](backend/app).
- **Frontend**: Next.js (TypeScript), Tailwind CSS, Mermaid. See [frontend](frontend).
- **Orchestration**: Docker Compose with a shared volume for cloned repos.

## Quick start (Docker Compose)

1. Copy the env template and add your OpenAI key:

```bash
cp .env.example .env
# edit .env and set OPENAI_API_KEY=sk-...
```

2. Build and run:

```bash
docker compose up --build
```

3. Open the UI: <http://localhost:3000> (API at <http://localhost:8000>).

> Without an OpenAI key the UI still loads and integrations run in mock mode, but the
> chat agent needs a key to reason and call tools.

## Local development (without Docker)

### Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS/Linux
pip install -r requirements.txt
# set env vars (or create backend/.env)
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
# open http://localhost:3000
```

Set `NEXT_PUBLIC_API_BASE` if the backend isn't on `http://localhost:8000`.

## Usage examples

Type these into the chat:

- `Clone https://github.com/pallets/flask and analyze it`
- `Show me the architecture diagram`
- `Generate the OpenAPI spec`
- `Show the service dependency map`
- `Draw a sequence diagram for user login`
- `What's the impact of changing AccountService?`
- `What's the business functionality of this repo?`
- `Get logs for correlation id req-9f8a in index app_prod`
- `Check Dynatrace health for account-service`

The agent keeps context, so after cloning a repo you can just say "draw the diagram".
Set a **default Splunk index** in Settings; if you give a correlation ID without an
index, that default is used automatically.

## Configuration

All settings are environment variables (see [.env.example](.env.example)).

| Variable | Description | Default |
| --- | --- | --- |
| `OPENAI_API_KEY` | OpenAI API key (required for chat) | — |
| `OPENAI_MODEL` | Model name | `gpt-4o-mini` |
| `OPENAI_BASE_URL` | Optional override (Azure/proxy) | — |
| `USE_MOCKS` | Use mock data for integrations | `true` |
| `CORS_ORIGINS` | Allowed origins (comma-separated) | `http://localhost:3000` |
| `NEXT_PUBLIC_API_BASE` | Backend URL used by the browser | `http://localhost:8000` |

### Wiring real integrations

Integrations default to **mock** mode. To use live data:

1. Set `USE_MOCKS=false`.
2. Provide credentials for the integrations you want live:

**Confluence**
- `CONFLUENCE_BASE_URL` (e.g. `https://yourorg.atlassian.net`)
- `CONFLUENCE_EMAIL`
- `CONFLUENCE_API_TOKEN`

**Splunk**
- `SPLUNK_BASE_URL` (e.g. `https://splunk.yourorg.com:8089`)
- `SPLUNK_TOKEN` (bearer token)
- `SPLUNK_DEFAULT_INDEX`

**Dynatrace**
- `DYNATRACE_BASE_URL` (e.g. `https://abc12345.live.dynatrace.com`)
- `DYNATRACE_API_TOKEN`

3. Restart the backend. Any integration left without credentials transparently falls
   back to mock mode. The current mode is shown in the sidebar and Settings panel.

Each integration is a small adapter with a `Mock*` and `Real*` implementation selected
by a `get_*()` factory — see [backend/app/integrations](backend/app/integrations). To
add a new integration, follow the same pattern and expose it as an agent tool in
[backend/app/agent/tools.py](backend/app/agent/tools.py).

## API reference

| Method | Path | Description |
| --- | --- | --- |
| `POST` | `/api/chat` | Chat turn, streamed as SSE (`{session_id, message}`) |
| `GET` | `/api/session/{id}` | Session messages + active repo |
| `POST` | `/api/repo/clone` | Clone & analyze (`{session_id, url}`) |
| `GET` | `/api/repo/diagram/{id}` | Mermaid architecture diagram for the active repo |
| `GET` | `/api/repo/openapi/{id}` | OpenAPI 3.0 spec (extracted or generated) |
| `GET` | `/api/repo/dependencies/{id}` | Service dependency map (Mermaid) |
| `GET` | `/api/repo/sequence/{id}?flow=...` | Sequence diagram for a flow (Mermaid) |
| `GET` | `/api/repo/impact/{id}?target=...` | Change-impact analysis for a target |
| `GET` | `/api/health` | Status + integration modes |

## Project structure

```
dev-gpt/
├─ backend/
│  ├─ app/
│  │  ├─ main.py            # FastAPI app + CORS + health
│  │  ├─ config.py          # env-driven settings
│  │  ├─ api/               # chat (SSE) + repo routes
│  │  ├─ agent/             # tool schemas + orchestrator loop
│  │  ├─ services/          # llm, repo_analyzer, diagram, architecture, code_context
│  │  ├─ integrations/      # confluence, splunk, dynatrace (mock/real)
│  │  └─ store/             # in-memory sessions + active repo
│  ├─ requirements.txt
│  └─ Dockerfile
├─ frontend/
│  ├─ app/                  # Next.js app router (layout, page)
│  ├─ components/           # chat, sidebar, settings, cards, mermaid
│  ├─ lib/                  # api client (SSE) + types
│  └─ Dockerfile
├─ docker-compose.yml
└─ .env.example
```

## Notes & limitations (v1)

- Sessions are **in-memory** (no database); restarting the backend clears history.
- No authentication / multi-tenant isolation yet.
- The real Splunk/Dynatrace/Confluence adapters use common API shapes; you may need to
  adjust field mappings to match your org's setup.
```
