# CittaMind Architecture

CittaMind uses a layered structure so the product can grow without mixing business logic into the vendored cc-mini copy.

## Layers

- `frontend`: Next.js + TypeScript workspace UI. It renders chat, task status, tool traces, and capability availability.
- `backend`: FastAPI API layer. It owns HTTP routing, schemas, configuration, and local runtime wiring.
- `agent_runtime`: Orchestrates sessions, tool traces, cc-mini adapter calls, and MiniMax adapter calls.
- `cc_mini adapter`: The backend boundary for cc-mini. It calls the wrapper and never imports `vendor/cc-mini` internals directly.
- `minimax adapter`: The backend boundary for MiniMax. It reads environment configuration and currently returns mock capability results.
- `research route`: Search and web-research boundary. The MVP returns a mock result until a real provider is selected.
- `tools`: Local tool placeholders for shell, file, GitHub, browser, and MiniMax actions.
- `skills`: Local skill descriptions used to organize future Agent behavior.
- `vendor/cc-mini`: A copy of `F:\code\cc-mini-main`. It is not the home for CittaMind product code.

## Request Flow

```text
Frontend
  -> Backend API
  -> Agent Runtime
  -> cc-mini adapter / MiniMax adapter / tools
  -> response
```

The first MVP path is:

```text
frontend/src/lib/api.ts
  -> backend/app/routes/chat.py
  -> backend/app/agent_runtime/runtime.py
  -> backend/app/adapters/cc_mini/client.py
  -> integration/cc_mini_wrapper/runner.py
  -> mock response
```

## Why cc-mini Is Not Modified Directly

The original `F:\code\cc-mini-main` project should remain a clean upstream source. Keeping CittaMind logic outside both the original source and the vendored copy makes upgrades, diffs, and rollback simpler. If a future change to `vendor/cc-mini` becomes necessary, it must be documented in `docs/cc-mini-integration.md` and `patches/cc-mini/README.md`.

## Extension Path

- Multi-Agent: add runtime coordinators under `backend/app/agent_runtime` and keep HTTP routes thin.
- Multi-tool: add tool implementations under `backend/app/tools` and route them through `tool_router.py`.
- Multi-model: add provider-specific adapters under `backend/app/adapters` and expose normalized capability methods.
- Real cc-mini: switch the wrapper from mock mode to subprocess execution, then only consider a minimal Python API integration if the CLI boundary is insufficient.
- Real MiniMax: enable real calls per capability from the adapter after official endpoint contracts are verified. Chat and vision have a guarded OpenAI-compatible path now.
