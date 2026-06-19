# Capability Engine Adapter

`client.py` owns the private capability engine boundary.

Current behavior:

- Chat and vision include an optional live-engine path.
- Image generation, video generation, speech, music, and web research are exposed as local MVP capability methods and return sandbox results by default.
- Live calls require `CITTAMIND_ENGINE_API_KEY` plus `CITTAMIND_ENABLE_LIVE_ENGINE=true` in a local untracked `.env`.

No secret belongs in source code, docs, tests, logs, or Git history.
