# CittaMind

CittaMind is an internal AI Agent workspace for wrapping cc-mini capabilities and exposing MiniMax multimodal capability entry points through a single local product surface.

## Positioning

CittaMind is built as a local MVP first. The current implementation focuses on project structure, frontend-backend connectivity, mock Agent responses, a vendored cc-mini copy, and clear adapter boundaries for future real integrations.

## Directory Structure

```text
CittaMind/
  frontend/                 Next.js + TypeScript workspace UI
  backend/                  FastAPI API and mock Agent runtime
  integration/              cc-mini wrapper boundary
  vendor/cc-mini/           Copy of F:\code\cc-mini-main
  docs/                     Architecture and integration notes
  patches/cc-mini/          Future vendor patch log
  scripts/                  Windows dev and check scripts
```

## Windows Local Startup

Install dependencies once:

```powershell
cd F:\code\CittaMind
python -m pip install -e .\backend
pnpm install
```

Start both backend and frontend:

```powershell
.\scripts\dev.ps1
```

The batch wrapper is also available:

```bat
scripts\dev.bat
```

## Local URLs

- Frontend: http://127.0.0.1:3100
- Backend: http://127.0.0.1:8100
- Health check: http://127.0.0.1:8100/api/health

## Environment Variables

Only `.env.example` is committed. A local `.env` may be created by `scripts/dev.ps1`, but it must not be committed.

```text
MINIMAX_API_KEY=
MINIMAX_GROUP_ID=
MINIMAX_BASE_URL=https://api.minimax.io
MINIMAX_DEFAULT_MODEL=MiniMax-M3
MINIMAX_ENABLE_REAL_CALLS=false
CC_MINI_VENDOR_PATH=./vendor/cc-mini
CITTAMIND_DATA_DIR=./backend/app/data
BACKEND_HOST=127.0.0.1
BACKEND_PORT=8100
FRONTEND_PORT=3100
NEXT_PUBLIC_BACKEND_URL=http://127.0.0.1:8100
```

## Current MVP Capabilities

- FastAPI backend with `/api/health`, `/api/capabilities`, `/api/chat`, and `/api/tasks`.
- MiniMax capability runner endpoints under `/api/minimax/{capability}` for chat, vision, image generation, video generation, speech, and music.
- Web research tool boundary at `/api/research/web`.
- Next.js dashboard with Chat Panel, Task Panel, Tool Trace Panel, and Capability Grid.
- Mock Agent runtime that returns an answer, task id, tool traces, model provider, and cc-mini mode.
- MiniMax adapter skeleton with chat, vision, image generation, video generation, speech, and music methods.
- cc-mini adapter that calls the wrapper layer instead of importing vendor internals.

## Current Mock Areas

- `/api/chat` returns a mock Agent response.
- MiniMax calls return `minimax_mock` responses and do not call the real API.
- MiniMax chat and vision have optional real-provider paths guarded by `MINIMAX_ENABLE_REAL_CALLS=true`.
- Image generation, video generation, speech, music, and web research are exposed as capability boundaries and remain mock in the MVP until each official API contract is confirmed.
- cc-mini execution returns `vendored_mock` through the wrapper.
- Tool traces are simulated for local workflow visibility.

## Roadmap

See [docs/roadmap.md](docs/roadmap.md).

## cc-mini Integration Principles

- The original project at `F:\code\cc-mini-main` is never modified by CittaMind.
- The vendored copy lives at `vendor/cc-mini` and should stay as close to the source copy as possible.
- CittaMind business logic must not be placed under `vendor/cc-mini`.
- Future execution should go through `backend/app/adapters/cc_mini/client.py` and `integration/cc_mini_wrapper/runner.py`.

## MiniMax Integration Principles

- No MiniMax API key is hard-coded in code, docs, logs, or tests.
- Credentials belong only in a local untracked `.env`.
- The current MiniMax client is a mock adapter.
- Real calls should be implemented only after confirming the official API contract for the selected MiniMax Token Plan.
