from __future__ import annotations

from fastapi import APIRouter

from backend.app.schemas import TasksResponse
from backend.app.storage import task_store

router = APIRouter(prefix="/api", tags=["tasks"])


@router.get("/tasks", response_model=TasksResponse)
async def tasks() -> TasksResponse:
    return TasksResponse(tasks=task_store.list())
