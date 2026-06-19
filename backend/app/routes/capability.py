from __future__ import annotations

from fastapi import APIRouter, HTTPException

from backend.app.adapters.capability_engine.client import CapabilityEngineClient
from backend.app.agent_runtime.tool_router import ToolRouter
from backend.app.config import get_settings
from backend.app.schemas import CapabilityRunRequest, CapabilityRunResponse

router = APIRouter(prefix="/api/capability", tags=["capability"])


@router.post("/{capability}", response_model=CapabilityRunResponse)
async def run_capability(capability: str, request: CapabilityRunRequest) -> CapabilityRunResponse:
    client = CapabilityEngineClient(get_settings())
    router_tools = ToolRouter()
    use_live_engine = request.use_live_engine

    if capability == "chat":
        result = await client.chat(request.prompt, use_live_engine=use_live_engine)
    elif capability == "vision":
        result = await client.vision(request.prompt, request.inputs, use_live_engine=use_live_engine)
    elif capability == "image_generation":
        result = await client.image_generation(request.prompt, use_live_engine=use_live_engine)
    elif capability == "video_generation":
        result = await client.video_generation(request.prompt, use_live_engine=use_live_engine)
    elif capability == "speech":
        result = await client.speech(request.prompt, use_live_engine=use_live_engine)
    elif capability == "music":
        result = await client.music(request.prompt, use_live_engine=use_live_engine)
    else:
        raise HTTPException(status_code=404, detail=f"Unsupported capability: {capability}")

    trace = router_tools.trace(
        f"capability_{capability}",
        f"Run {capability} capability",
        f"{result['engine']} returned {result['mode']} result",
        mode=result["mode"],
    )
    return CapabilityRunResponse(
        capability=capability,
        engine=result["engine"],
        mode=result["mode"],
        result=result,
        tool_traces=[trace],
    )
