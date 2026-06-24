from __future__ import annotations

from fastapi import APIRouter

from backend.app.config import get_settings
from backend.app.schemas import UsageQuota
from backend.app.usage import UsageTracker

router = APIRouter(prefix="/api", tags=["usage"])


@router.get("/usage", response_model=UsageQuota)
async def usage() -> UsageQuota:
    return UsageTracker(get_settings()).snapshot()

