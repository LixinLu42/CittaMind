from __future__ import annotations

import re
from pathlib import Path
from urllib.parse import unquote
from uuid import uuid4

from fastapi import APIRouter, Header, HTTPException, Request, status
from fastapi.responses import FileResponse

from backend.app.config import get_settings
from backend.app.schemas import Attachment

router = APIRouter(prefix="/api/attachments", tags=["attachments"])
MAX_ATTACHMENT_BYTES = 15 * 1024 * 1024
SAFE_ID = re.compile(r"^attachment_[a-f0-9]{16}$")


def _upload_dir() -> Path:
    path = get_settings().data_dir / "uploads"
    path.mkdir(parents=True, exist_ok=True)
    return path


@router.post("", response_model=Attachment, status_code=status.HTTP_201_CREATED)
async def upload_attachment(
    request: Request,
    x_filename: str = Header(default="attachment"),
    content_type: str = Header(default="application/octet-stream"),
) -> Attachment:
    body = await request.body()
    if not body:
        raise HTTPException(status_code=400, detail="Attachment is empty")
    if len(body) > MAX_ATTACHMENT_BYTES:
        raise HTTPException(status_code=413, detail="Attachment exceeds 15 MB")

    original_name = Path(unquote(x_filename)).name or "attachment"
    suffix = Path(original_name).suffix[:12].lower()
    attachment_id = f"attachment_{uuid4().hex[:16]}"
    (_upload_dir() / f"{attachment_id}{suffix}").write_bytes(body)
    return Attachment(
        id=attachment_id,
        name=original_name,
        url=f"/api/attachments/{attachment_id}/{original_name}",
        mime_type=content_type,
        size=len(body),
    )


@router.get("/{attachment_id}/{filename:path}")
async def download_attachment(attachment_id: str, filename: str) -> FileResponse:
    if not SAFE_ID.match(attachment_id):
        raise HTTPException(status_code=404, detail="Attachment not found")
    safe_name = Path(filename).name
    suffix = Path(safe_name).suffix[:12].lower()
    path = _upload_dir() / f"{attachment_id}{suffix}"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Attachment not found")
    return FileResponse(path, filename=safe_name)
