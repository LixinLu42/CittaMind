# CittaMind

CittaMind is a commercial AI Agent workspace for multimodal automation, project execution, research, and intelligent operations.

## Positioning

CittaMind is built as a local-first workspace. Text conversations use the vendored runtime's native session and engine layers, while multimodal and research features remain behind independent capability boundaries.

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

- Application: http://127.0.0.1:10003
- Health check: http://127.0.0.1:10003/api/health
- Internal backend: http://127.0.0.1:8100

The application has one fixed public port: `10003`. Next.js serves the UI and
proxies same-origin `/api/*` requests to the loopback-only FastAPI service.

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

- FastAPI backend with `/api/health`, `/api/capabilities`, `/api/chat`, and `/api/tasks`.
- Persistent conversations with independent `?session=` URLs and automatic restore.
- SSE token streaming with live execution stages and tool traces.
- Native JSONL sessions with full-history resume and one-time migration from the legacy conversation file.
- Raw attachment upload (15 MB per file) with image previews and downloads.
- Three-column Agent workspace with conversation history, chat, and execution inspector.
- Structured messages for Markdown, code blocks, links, images, and generated artifacts.
- Capability runner endpoint under `/api/capability/{capability}` for chat, vision, image generation, video generation, speech, and music.
- Web research tool boundary at `/api/research/web`.
- Next.js dashboard with Chat Panel, Task Panel, Tool Trace Panel, and Capability Grid.
- Live text conversation runtime that returns an answer, task id, tool traces, engine mode, and runtime mode.
- Capability engine skeleton with chat, vision, image generation, video generation, speech, and music methods.
- Local engineering runtime boundary for future code and project automation workflows.

## Current Sandbox Areas

- Multimodal capability calls return sandbox responses unless their live contracts are explicitly enabled locally.
- Image generation, video generation, speech, music, and web research are exposed as capability boundaries and remain sandboxed in the MVP until each live contract is confirmed.
- Text chat requires a configured live engine and never falls back to a hard-coded response.

## Roadmap

See [docs/roadmap.md](docs/roadmap.md).

## Runtime Integration Principles

- Product logic must stay outside private runtime copies.
- Runtime execution should go through adapter and wrapper boundaries.
- Credentials belong only in a local untracked `.env`.
- API keys must not be hard-coded in code, docs, tests, logs, or committed configuration.
