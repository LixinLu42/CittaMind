# CittaMind

CittaMind is a commercial AI Agent workspace for multimodal automation, project execution, research, and intelligent operations.

## Positioning

CittaMind is built as a local-first workspace. Text conversations use the vendored runtime's native session and engine layers, while multimodal and research features remain behind independent capability boundaries.

## Directory Structure

```text
CittaMind/
  frontend/                 Next.js + TypeScript workspace UI
  backend/                  FastAPI API, Agent runtime, and capability adapters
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

- Application: http://127.0.0.1:10003
- Health check: http://127.0.0.1:10003/api/health
- Internal backend: http://127.0.0.1:8100

The application has one fixed public port: `10003`. Next.js serves the UI and
proxies same-origin `/api/*` requests to the loopback-only FastAPI service.

## Environment Variables

Only `.env.example` is committed. A local `.env` may be created by `scripts/dev.ps1`, but it must not be committed.

```text
CITTAMIND_ENGINE_API_KEY=
CITTAMIND_ENGINE_BASE_URL=
CITTAMIND_ENGINE_DEFAULT_MODEL=
CITTAMIND_ENABLE_LIVE_ENGINE=false
CITTAMIND_LOCAL_RUNTIME_PATH=
CITTAMIND_DATA_DIR=./backend/app/data
CITTAMIND_USAGE_ENABLED=true
CITTAMIND_USAGE_COST_MULTIPLIER=2
CITTAMIND_USAGE_LIMIT_5H_POINTS=900
CITTAMIND_USAGE_LIMIT_DAILY_POINTS=1600
CITTAMIND_USAGE_LIMIT_WEEKLY_POINTS=6000
BACKEND_HOST=127.0.0.1
BACKEND_PORT=8100
FRONTEND_PORT=10003
BACKEND_INTERNAL_URL=http://127.0.0.1:8100
NEXT_PUBLIC_BACKEND_URL=
```

## Linux Deployment

The production deployment is fixed to:

- Directory: `/mnt1/0316_results/nlp/llx/code/CittaMind`
- Public port: `10003`
- Services: `cittamind-backend.service` and `cittamind-frontend.service`

On the target server, run:

```bash
cd /mnt1/0316_results/nlp/llx/code/CittaMind
./deploy/install.sh
```

## Current MVP Capabilities

- FastAPI backend with `/api/health`, `/api/capabilities`, `/api/chat`, `/api/chat/stream`, `/api/conversations`, `/api/attachments`, `/api/generated`, and `/api/tasks`.
- Persistent conversations with independent `?session=` URLs and automatic restore.
- SSE token streaming with live execution stages and tool traces.
- Native JSONL sessions with full-history resume and one-time migration from the legacy conversation file.
- Raw attachment upload (15 MB per file) with image previews and downloads.
- Three-column Agent workspace with conversation history, chat, and execution inspector.
- Structured messages for Markdown, code blocks, links, images, and generated artifacts.
- Next.js workspace with conversation history, chat, execution activity, task history, and artifact panels.
- Live text conversation runtime that returns an answer, task id, tool traces, engine mode, and runtime mode.
- Capability engine adapter used by runtime tools for web search, image understanding, image generation, video generation, video task lookup, speech, and music.

## Current Sandbox Areas

- Capability adapter methods return sandbox responses when live execution is not configured.
- Text chat requires a configured live engine and never falls back to a hard-coded response.

## Roadmap

See [docs/roadmap.md](docs/roadmap.md).

## Runtime Integration Principles

- Product logic must stay outside private runtime copies.
- Runtime execution should go through backend adapter boundaries.
- Credentials belong only in a local untracked `.env`.
- API keys must not be hard-coded in code, docs, tests, logs, or committed configuration.
