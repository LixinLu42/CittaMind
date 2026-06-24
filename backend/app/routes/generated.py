from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from backend.app.config import get_settings


router = APIRouter(prefix="/api/generated", tags=["generated"])


@router.get("/{kind}/{filename}")
async def download_generated(kind: str, filename: str) -> FileResponse:
    if kind not in {"speech", "music", "images", "video", "files"}:
        raise HTTPException(status_code=404, detail="Generated asset not found.")
    if Path(filename).name != filename:
        raise HTTPException(status_code=404, detail="Generated asset not found.")

    settings = get_settings()
    path = settings.generated_dir / kind / filename
    if not path.exists() or not path.is_file():
        raise HTTPException(status_code=404, detail="Generated asset not found.")
    return FileResponse(path)
