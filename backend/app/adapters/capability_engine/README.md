# Capability Engine Adapter

`client.py` owns the private capability engine boundary.

Current behavior:

- Image understanding, image generation, video generation, speech, music, and web research are exposed as adapter methods for runtime tools.
- Methods return sandbox results when live execution is not configured.
- Live calls require `CITTAMIND_ENGINE_API_KEY` plus `CITTAMIND_ENABLE_LIVE_ENGINE=true` in a local untracked `.env`.

No secret belongs in source code, docs, tests, logs, or Git history.
