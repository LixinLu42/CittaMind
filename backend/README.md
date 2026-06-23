# CittaMind Backend

FastAPI backend for the local CittaMind MVP.

## Run

```powershell
cd F:\code\CittaMind
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8100 --reload
```

## API

- `GET /api/health`
- `GET /api/capabilities`
- `POST /api/chat`
- `POST /api/chat/stream`
- `GET/POST /api/conversations`
- `GET/PATCH/DELETE /api/conversations/{session_id}`
- `POST /api/conversations/{session_id}/messages`
- `POST /api/attachments`
- `GET /api/attachments/{attachment_id}/{filename}`
- `GET /api/tasks`
- `POST /api/capability/{capability}`
- `POST /api/research/web`

Text chat uses the vendored runtime's native engine and JSONL session store when live execution is configured. Other capability calls remain sandboxed until their individual live contracts are enabled.

Legacy `backend/app/data/conversations.json` content is migrated once into the native session directory. The legacy file is retained as a backup but is no longer read after the migration marker is written.
