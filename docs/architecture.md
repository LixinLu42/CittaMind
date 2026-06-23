# CittaMind Architecture

CittaMind uses a layered structure so the product can grow without mixing business logic into private runtime copies.

## Layers

- `frontend`: Next.js + TypeScript workspace UI. It renders chat, task status, tool traces, and capability availability.
- `backend`: FastAPI API layer. It owns HTTP routing, schemas, configuration, and local runtime wiring.
- `agent_runtime`: Orchestrates HTTP progress events, task traces, and calls into the native conversation engine.
- `runtime adapter`: The backend boundary for local engineering automation.
- `capability adapter`: The backend boundary for chat, multimodal generation, speech, music, and vision capabilities.
- `runtime tools`: Tool definitions registered with the vendored runtime for web search, image understanding, image generation, video, speech, and music.
- `project skill`: `.cc-mini/skills/cittamind-capability-routing/SKILL.md` describes capability routing without changing vendored source.
- `vendor`: Private runtime copies. It is not the home for CittaMind product code.

## Request Flow

```text
Frontend
  -> Backend API
  -> Agent Runtime
  -> Runtime Engine + SessionStore
  -> response
```

The first MVP path is:

```text
frontend/src/lib/api.ts
  -> backend/app/routes/chat.py
  -> backend/app/agent_runtime/runtime.py
  -> backend/app/adapters/engineering_runtime/client.py
  -> vendored Engine + SessionStore
  -> streamed response
```

## Why Private Runtime Copies Are Not Modified Directly

Private runtime copies should remain clean upstream snapshots. Keeping CittaMind logic outside those copies makes upgrades, diffs, and rollback simpler. If a future runtime patch becomes necessary, record it under `patches`.

## Extension Path

- Multi-Agent: add runtime coordinators under `backend/app/agent_runtime` and keep HTTP routes thin.
- Multi-tool: add tool implementations in adapter-backed runtime tool builders, keeping HTTP routes thin.
- Multi-engine: add private adapters under `backend/app/adapters` and expose normalized capability methods.
- Live multimodal capabilities: enable live calls per capability from the adapter after endpoint contracts are verified.
