from __future__ import annotations

from fastapi import APIRouter, HTTPException

from backend.app.adapters.minimax.client import MiniMaxClient
from backend.app.agent_runtime.tool_router import ToolRouter
from backend.app.config import get_settings
from backend.app.schemas import CapabilityRunRequest, CapabilityRunResponse

router = APIRouter(prefix="/api/minimax", tags=["minimax"])


@router.post("/{capability}", response_model=CapabilityRunResponse)
async def run_minimax_capability(capability: str, request: CapabilityRunRequest) -> CapabilityRunResponse:
    client = MiniMaxClient(get_settings())
    router_tools = ToolRouter()
    use_real = request.use_real_provider

    if capability == "chat":
        result = await client.chat(request.prompt, use_real_provider=use_real)
    elif capability == "vision":
        result = await client.vision(request.prompt, request.inputs, use_real_provider=use_real)
    elif capability == "image_generation":
        result = await client.image_generation(request.prompt, use_real_provider=use_real)
    elif capability == "video_generation":
        result = await client.video_generation(request.prompt, use_real_provider=use_real)
    elif capability == "speech":
        result = await client.speech(request.prompt, use_real_provider=use_real)
    elif capability == "music":
        result = await client.music(request.prompt, use_real_provider=use_real)
    else:
        raise HTTPException(status_code=404, detail=f"Unsupported MiniMax capability: {capability}")

    trace = router_tools.trace(
        f"minimax_{capability}",
        f"Run {capability} capability",
        f"{result['provider']} returned {result['mode']} result",
        mode=result["mode"],
    )
    return CapabilityRunResponse(
        capability=capability,
        provider=result["provider"],
        mode=result["mode"],
        result=result,
        tool_traces=[trace],
    )
