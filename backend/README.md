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
- `GET /api/tasks`
- `POST /api/minimax/{capability}`
- `POST /api/research/web`

MiniMax and cc-mini calls default to mock mode unless real provider calls are explicitly enabled through local environment variables.
