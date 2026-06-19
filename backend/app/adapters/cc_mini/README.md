# cc-mini Adapter

This adapter is the only backend entry point for cc-mini.

Rules:

- Do not import `vendor/cc-mini` internals throughout the backend.
- Call `integration/cc_mini_wrapper/runner.py` from here.
- Keep CittaMind product logic outside `vendor/cc-mini`.
- The MVP returns a `vendored_mock` result.
