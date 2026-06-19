# CittaMind Architecture

CittaMind uses a layered structure so the product can grow without mixing business logic into private runtime copies.

## Layers

- `frontend`: Next.js + TypeScript workspace UI. It renders chat, task status, tool traces, and capability availability.
- `backend`: FastAPI API layer. It owns HTTP routing, schemas, configuration, and local runtime wiring.
- `agent_runtime`: Orchestrates sessions, tool traces, capability engine calls, and local runtime calls.
- `runtime adapter`: The backend boundary for local engineering automation.
- `capability adapter`: The backend boundary for chat, multimodal generation, speech, music, and vision capabilities.
- `research route`: Search and web-research boundary. The MVP returns a sandbox result until a live search engine is selected.
- `tools`: Local tool placeholders for shell, file, GitHub, browser, and capability actions.
- `skills`: Local skill descriptions used to organize future Agent behavior.
- `vendor`: Private runtime copies. It is not the home for CittaMind product code.

## Request Flow

```text
Frontend
  -> Backend API
  -> Agent Runtime
  -> capability adapters / tools
  -> response
```

The first MVP path is:

```text
frontend/src/lib/api.ts
  -> backend/app/routes/chat.py
  -> backend/app/agent_runtime/runtime.py
  -> backend/app/adapters
  -> integration wrapper
  -> sandbox response
```

## Why Private Runtime Copies Are Not Modified Directly

Private runtime copies should remain clean upstream snapshots. Keeping CittaMind logic outside those copies makes upgrades, diffs, and rollback simpler. If a future runtime patch becomes necessary, record it under `patches`.

## Extension Path

- Multi-Agent: add runtime coordinators under `backend/app/agent_runtime` and keep HTTP routes thin.
- Multi-tool: add tool implementations under `backend/app/tools` and route them through `tool_router.py`.
- Multi-engine: add private adapters under `backend/app/adapters` and expose normalized capability methods.
- Live engineering runtime: switch the wrapper from sandbox mode to subprocess execution after the CLI boundary is stable.
- Live multimodal capabilities: enable live calls per capability from the adapter after endpoint contracts are verified.
