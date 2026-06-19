from __future__ import annotations

from fastapi import APIRouter

from backend.app.config import get_settings
from backend.app.schemas import HealthResponse

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(
        minimax_configured=settings.minimax_configured,
        minimax_mode="real_ready" if settings.minimax_enable_real_calls else "mock",
    )
