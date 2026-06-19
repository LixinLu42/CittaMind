# MiniMax Adapter

`client.py` owns the MiniMax provider boundary.

Current behavior:

- Chat and vision include an optional real-provider path through the official OpenAI-compatible chat endpoint.
- Image generation, video generation, speech, music, and web research are exposed as local MVP capability methods and return mock results by default.
- Real calls require `MINIMAX_API_KEY` plus `MINIMAX_ENABLE_REAL_CALLS=true` in a local untracked `.env`.

No MiniMax secret belongs in source code, docs, tests, logs, or Git history.
