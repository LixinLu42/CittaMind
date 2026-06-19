# CittaMind

CittaMind is a commercial AI Agent workspace for multimodal automation, project execution, research, and intelligent operations.

## Positioning

CittaMind is built as a local MVP first. The current implementation focuses on project structure, frontend-backend connectivity, sandbox Agent responses, task traces, and clean capability boundaries for future live integrations.

## Directory Structure

```text
CittaMind/
  frontend/                 Next.js + TypeScript workspace UI
  backend/                  FastAPI API and sandbox Agent runtime
  integration/              Local runtime wrapper boundary
  vendor/                   Private runtime copy
  docs/                     Architecture and product notes
  patches/                  Future runtime patch log
  scripts/                  Windows dev and check scripts
```

## Windows Local Startup

Install dependencies once:

```powershell
cd F:\code\CittaMind
python -m pip install -e .\backend
pnpm install
```

### One-click startup

From PowerShell, run the root startup script:

```powershell
cd F:\code\CittaMind
.\start.ps1
```

You can also double-click `start.bat`, or run it from a terminal:

```bat
cd /d F:\code\CittaMind
start.bat
```

The startup script launches both services in the background, waits for the health checks to pass, and then prints the frontend and backend URLs.

### Development entrypoint

The underlying development script can also be run directly:

```powershell
.\scripts\dev.ps1
```

Its batch wrapper is:

```bat
scripts\dev.bat
```

Run project checks with:

```powershell
.\scripts\check.ps1
```

## Local URLs

- Frontend: http://127.0.0.1:3100
- Backend: http://127.0.0.1:8100
- Health check: http://127.0.0.1:8100/api/health

## Environment Variables

Only `.env.example` is committed. A local `.env` may be created by `scripts/dev.ps1`, but it must not be committed.

```text
CITTAMIND_ENGINE_API_KEY=
CITTAMIND_ENGINE_GROUP_ID=
CITTAMIND_ENGINE_BASE_URL=
CITTAMIND_ENGINE_DEFAULT_MODEL=
CITTAMIND_ENABLE_LIVE_ENGINE=false
CITTAMIND_LOCAL_RUNTIME_PATH=
CITTAMIND_DATA_DIR=./backend/app/data
BACKEND_HOST=127.0.0.1
BACKEND_PORT=8100
FRONTEND_PORT=3100
NEXT_PUBLIC_BACKEND_URL=http://127.0.0.1:8100
```

## Current MVP Capabilities

- FastAPI backend with `/api/health`, `/api/capabilities`, `/api/chat`, and `/api/tasks`.
- Capability runner endpoint under `/api/capability/{capability}` for chat, vision, image generation, video generation, speech, and music.
- Web research tool boundary at `/api/research/web`.
- Next.js dashboard with Chat Panel, Task Panel, Tool Trace Panel, and Capability Grid.
- Sandbox Agent runtime that returns an answer, task id, tool traces, engine mode, and runtime mode.
- Capability engine skeleton with chat, vision, image generation, video generation, speech, and music methods.
- Local engineering runtime boundary for future code and project automation workflows.

## Current Sandbox Areas

- `/api/chat` returns a sandbox Agent response.
- Capability calls return sandbox responses and do not call external services unless live execution is explicitly enabled locally.
- Image generation, video generation, speech, music, and web research are exposed as capability boundaries and remain sandboxed in the MVP until each live contract is confirmed.
- Tool traces are simulated for local workflow visibility.

## Roadmap

See [docs/roadmap.md](docs/roadmap.md).

## Runtime Integration Principles

- Product logic must stay outside private runtime copies.
- Runtime execution should go through adapter and wrapper boundaries.
- Credentials belong only in a local untracked `.env`.
- API keys must not be hard-coded in code, docs, tests, logs, or committed configuration.
