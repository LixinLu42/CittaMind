from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.app.auth import AUTH_COOKIE_NAME, verify_session_token
from backend.app.async_artifacts import recover_pending_async_artifacts
from backend.app.config import get_settings
from backend.app.routes import attachments, auth, capabilities, chat, conversations, generated, health, tasks, usage
from backend.app.storage import get_conversation_store


settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    recover_pending_async_artifacts(get_conversation_store(), settings)
    yield


app = FastAPI(
    title="CittaMind API",
    version="0.1.0",
    description="Local MVP backend for CittaMind capability orchestration.",
    lifespan=lifespan,
)
app.state.settings = settings

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

PUBLIC_API_PATHS = {
    "/api/health",
    "/api/auth/login",
    "/api/auth/logout",
    "/api/auth/session",
}


@app.middleware("http")
async def require_authenticated_api(request: Request, call_next):
    if request.method == "OPTIONS":
        return await call_next(request)
    if request.url.path.startswith("/api/") and request.url.path not in PUBLIC_API_PATHS:
        token = request.cookies.get(AUTH_COOKIE_NAME)
        if not verify_session_token(token, settings):
            return JSONResponse({"detail": "Not authenticated"}, status_code=401)
    return await call_next(request)


app.include_router(health.router)
app.include_router(auth.router)
app.include_router(capabilities.router)
app.include_router(chat.router)
app.include_router(conversations.router)
app.include_router(attachments.router)
app.include_router(generated.router)
app.include_router(tasks.router)
app.include_router(usage.router)


@app.get("/")
async def root() -> dict[str, str]:
    return {"service": "CittaMind", "status": "ok"}
