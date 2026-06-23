# Engineering Runtime Adapter

This adapter is the only backend entry point for the local engineering runtime.

Rules:

- Do not import private runtime internals throughout the backend.
- Call the integration wrapper from here.
- Keep CittaMind product logic outside private runtime copies.
- Text conversations execute through the vendored runtime's native engine and session store.
- The generic project task wrapper remains sandboxed until its subprocess boundary is enabled.
