# Local Runtime Integration

## Boundary

- Original local runtime source is kept outside the CittaMind product tree.
- CittaMind stores a private runtime copy under `vendor`.
- Product logic must not be added under private runtime copies.
- Backend code should call the runtime through adapter boundaries.

## Current Integration

- Text chat is executed through the runtime's native `Engine`.
- Conversation persistence and resume use the runtime's native `SessionStore` JSONL format.
- CittaMind adds Web/API metadata through a subclass in the backend adapter; no source file under `vendor/cc-mini` is edited.
- The old `conversations.json` store is imported once into native sessions and is no longer an active data source.

## Future Patch Policy

If a private runtime copy must be changed later, record:

- reason
- changed files
- upstream compatibility impact
- rollback path

Patch notes should also be mirrored in `patches`.
