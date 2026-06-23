from __future__ import annotations

from fastapi import APIRouter

from backend.app.config import get_settings
from backend.app.schemas import CapabilitiesResponse, Capability

router = APIRouter(prefix="/api", tags=["capabilities"])


@router.get("/capabilities", response_model=CapabilitiesResponse)
async def capabilities() -> CapabilitiesResponse:
    settings = get_settings()
    engine_mode = "production_ready" if settings.live_engine_enabled else "sandbox"
    items = [
        Capability(id="chat", name="Chat", description="Conversational Agent entry point.", engine="CittaMind Engine", mode=engine_mode),
        Capability(id="vision", name="Vision", description="Image understanding capability boundary.", engine="CittaMind Engine", mode=engine_mode),
        Capability(id="image_generation", name="Image Generation", description="Image generation capability boundary.", engine="CittaMind Engine", mode="sandbox"),
        Capability(id="video_generation", name="Video Generation", description="Video generation capability boundary.", engine="CittaMind Engine", mode="sandbox"),
        Capability(id="speech", name="Speech", description="Speech synthesis capability boundary.", engine="CittaMind Engine", mode="sandbox"),
        Capability(id="music", name="Music", description="Music generation capability boundary.", engine="CittaMind Engine", mode="sandbox"),
        Capability(id="coding_agent", name="Coding Agent", description="Engineering intelligence entry point.", engine="CittaMind Runtime", mode=engine_mode),
        Capability(id="project_automation", name="Project Automation", description="Task workflow automation surface.", engine="CittaMind Runtime", mode=engine_mode),
        Capability(id="web_research", name="Web Research", description="Search and research tool boundary.", engine="CittaMind Runtime", mode="sandbox"),
    ]
    return CapabilitiesResponse(capabilities=items)
