# Local Runtime Integration

## Boundary

- Original local runtime source is kept outside the CittaMind product tree.
- CittaMind stores a private runtime copy under `vendor`.
- Product logic must not be added under private runtime copies.
- Backend code should call the runtime through adapter and wrapper boundaries.

## Current MVP

The wrapper returns a sandbox result. It verifies the runtime path boundary but does not execute the runtime. The current private copy has not been modified for CittaMind product logic.

## Future Patch Policy

If a private runtime copy must be changed later, record:

- reason
- changed files
- upstream compatibility impact
- rollback path

Patch notes should also be mirrored in `patches`.
