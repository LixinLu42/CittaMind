from __future__ import annotations

from fastapi import APIRouter

from backend.app.config import get_settings
from backend.app.schemas import CapabilitiesResponse, Capability

router = APIRouter(prefix="/api", tags=["capabilities"])


@router.get("/capabilities", response_model=CapabilitiesResponse)
async def capabilities() -> CapabilitiesResponse:
    settings = get_settings()
    minimax_mode = "real_ready" if settings.minimax_enable_real_calls else "mock"
    items = [
        Capability(id="chat", name="Chat", description="Conversational Agent entry point.", provider="MiniMax", mode=minimax_mode),
        Capability(id="vision", name="Vision", description="Image understanding through the MiniMax adapter.", provider="MiniMax", mode=minimax_mode),
        Capability(id="image_generation", name="Image Generation", description="Image generation capability boundary.", provider="MiniMax", mode="mock"),
        Capability(id="video_generation", name="Video Generation", description="Video generation capability boundary.", provider="MiniMax", mode="mock"),
        Capability(id="speech", name="Speech", description="Speech synthesis capability boundary.", provider="MiniMax", mode="mock"),
        Capability(id="music", name="Music", description="Music generation capability boundary.", provider="MiniMax", mode="mock"),
        Capability(id="coding_agent", name="Coding Agent", description="cc-mini vendored wrapper entry point.", provider="cc-mini", mode="vendored_mock"),
        Capability(id="project_automation", name="Project Automation", description="Task workflow automation surface.", provider="CittaMind", mode="mock"),
        Capability(id="web_research", name="Web Research", description="Search and research tool boundary.", provider="CittaMind", mode="mock"),
    ]
    return CapabilitiesResponse(capabilities=items)
