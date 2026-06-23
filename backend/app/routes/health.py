from __future__ import annotations

from fastapi import APIRouter

from backend.app.config import get_settings
from backend.app.schemas import HealthResponse

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    settings = get_settings()
    live_ready = settings.live_engine_configured and settings.live_engine_enabled
    return HealthResponse(
        live_engine_available=live_ready,
        engine_mode="production_ready" if live_ready else "sandbox",
        runtime_mode="production_ready" if live_ready else "unavailable",
    )
