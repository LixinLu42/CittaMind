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

## Capability Modules

- `web_search`
- `understand_image`
- `image_generation`
- `video_generation`
- `query_video`
- `speech`
- `music`

## Live Integration Rules

1. Keep engine-specific payloads inside the capability adapter.
2. Return normalized capability results to the runtime tools.
3. Add tests that use mocked HTTP responses and never include real secrets.
