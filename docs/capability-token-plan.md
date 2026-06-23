# Capability Token Plan

## Goal

CittaMind will use a private multimodal capability engine for chat, vision, image generation, video generation, speech, and music.

## Current Deployment

Text chat uses MiniMax's OpenAI-compatible API when the guarded live-engine configuration is complete. No live request is sent unless `CITTAMIND_ENABLE_LIVE_ENGINE=true` is set in a local untracked `.env`.

```text
CITTAMIND_ENGINE_BASE_URL=https://api.minimax.io/v1
CITTAMIND_ENGINE_DEFAULT_MODEL=MiniMax-M3
CITTAMIND_ENGINE_MAX_TOKENS=2048
CITTAMIND_ENABLE_LIVE_ENGINE=true
```

The current OpenAI-compatible endpoint does not require a Group ID.

Region-specific base URLs:

- Global account: `https://api.minimax.io/v1`
- Mainland China account: `https://api.minimaxi.com/v1`

## Credential Rules

- `CITTAMIND_ENGINE_API_KEY` may only be placed in a local untracked `.env`.
- API keys must not be written into code, README files, logs, tests, or committed configuration.
- `.env.example` must stay empty for secret values.

## Planned Capability Modules

- `chat`
- `vision`
- `image_generation`
- `video_generation`
- `speech`
- `music`

## Live Integration Plan

After confirming the live capability contract:

1. Confirm the current endpoint and payload for each capability.
2. Add request and response models to the private capability adapter.
3. Implement authenticated HTTP calls with timeout and error handling.
4. Keep engine-specific payloads inside the adapter.
5. Return normalized capability results to the Agent runtime.
6. Add tests that use mocked HTTP responses and never include real secrets.
