# cc-mini Integration

## Paths

- Original cc-mini source: `F:\code\cc-mini-main`
- CittaMind vendored copy: `vendor/cc-mini`

## Rules

- The original project is never modified by CittaMind.
- The vendored copy should remain as close to the source copy as possible.
- CittaMind business logic must not be added under `vendor/cc-mini`.
- Backend code should call cc-mini through `backend/app/adapters/cc_mini/client.py`.
- The adapter should call `integration/cc_mini_wrapper/runner.py`.
- The wrapper should isolate future CLI or subprocess behavior from the rest of the backend.

## Current MVP

The wrapper returns a mock result with `cc_mini_mode=vendored_mock`. It verifies the vendor path boundary but does not execute cc-mini. The current copy under `vendor/cc-mini` has not been modified for CittaMind product logic.

## Future Vendor Changes

If `vendor/cc-mini` must be changed later, record:

- Reason for the change.
- Files changed.
- Impact scope.
- Whether the change should be upstreamed to the original project.

Patch notes should also be mirrored in `patches/cc-mini/README.md`.
