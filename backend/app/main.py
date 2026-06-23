from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.config import get_settings
from backend.app.routes import attachments, capabilities, capability, chat, conversations, generated, health, research, tasks


settings = get_settings()

app = FastAPI(
    title="CittaMind API",
    version="0.1.0",
    description="Local MVP backend for CittaMind capability orchestration.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(capabilities.router)
app.include_router(chat.router)
app.include_router(conversations.router)
app.include_router(attachments.router)
app.include_router(generated.router)
app.include_router(tasks.router)
app.include_router(capability.router)
app.include_router(research.router)


@app.get("/")
async def root() -> dict[str, str]:
    return {"service": "CittaMind", "status": "ok"}
