# MiniMax Token Plan

## Goal

CittaMind will use MiniMax as a multimodal provider for chat, vision, image generation, video generation, speech, and music capabilities.

## Current MVP

The current implementation provides an adapter skeleton and mock responses. Chat and vision also include a guarded real-provider path using the official OpenAI-compatible chat endpoint at `https://api.minimax.io/v1/chat/completions`. No real request is sent unless `MINIMAX_ENABLE_REAL_CALLS=true` is set in a local untracked `.env`.

## Credential Rules

- `MINIMAX_API_KEY` may only be placed in a local untracked `.env`.
- API keys must not be written into code, README files, logs, tests, or committed configuration.
- `.env.example` must stay empty for secret values.

## Planned Capability Modules

- `chat`
- `vision`
- `image_generation`
- `video_generation`
- `speech`
- `music`

## Real Integration Plan

After confirming the official MiniMax API documentation for the selected Token Plan:

1. Confirm the current official endpoint and payload for each capability.
2. Add request and response models to `backend/app/adapters/minimax/client.py`.
3. Implement authenticated HTTP calls with timeout and error handling.
4. Keep provider-specific payloads inside the adapter.
5. Return normalized capability results to the Agent runtime.
6. Add tests that use mocked HTTP responses and never include real secrets.
