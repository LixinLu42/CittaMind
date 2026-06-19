# cc-mini Wrapper

This folder isolates CittaMind from cc-mini internals.

MVP behavior:

- `runner.py` returns a mock result.
- `process_bridge.py` documents the future subprocess boundary shape.

Future behavior:

1. Detect a stable cc-mini CLI or entry script.
2. Execute it through subprocess with explicit working directory and timeouts.
3. Normalize stdout/stderr into tool traces.
4. Keep all CittaMind orchestration outside `vendor/cc-mini`.
