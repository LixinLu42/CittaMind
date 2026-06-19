from __future__ import annotations

from fastapi import APIRouter

from backend.app.agent_runtime.runtime import AgentRuntime
from backend.app.config import get_settings
from backend.app.schemas import ChatRequest, ChatResponse

router = APIRouter(prefix="/api", tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    runtime = AgentRuntime(get_settings())
    return await runtime.chat(request)
