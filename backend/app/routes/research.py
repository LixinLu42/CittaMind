from __future__ import annotations

from fastapi import APIRouter

from backend.app.adapters.minimax.client import MiniMaxClient
from backend.app.agent_runtime.tool_router import ToolRouter
from backend.app.config import get_settings
from backend.app.schemas import WebResearchRequest, WebResearchResponse

router = APIRouter(prefix="/api/research", tags=["research"])


@router.post("/web", response_model=WebResearchResponse)
async def web_research(request: WebResearchRequest) -> WebResearchResponse:
    client = MiniMaxClient(get_settings())
    result = await client.web_research(request.query, use_real_provider=request.use_real_provider)
    trace = ToolRouter().trace(
        "web_research",
        request.query,
        result["results"][0]["snippet"],
        mode=result["mode"],
    )
    return WebResearchResponse(
        query=request.query,
        provider=result["provider"],
        mode=result["mode"],
        results=result["results"],
        tool_traces=[trace],
    )
