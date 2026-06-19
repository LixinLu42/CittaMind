from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, Field


CapabilityId = Literal[
    "chat",
    "vision",
    "image_generation",
    "video_generation",
    "speech",
    "music",
    "coding_agent",
    "project_automation",
    "web_research",
]


class HealthResponse(BaseModel):
    status: str = "ok"
    service: str = "CittaMind"
    version: str = "0.1.0"
    minimax_configured: bool
    minimax_mode: str
    cc_mini_mode: str = "vendored_mock"


class Capability(BaseModel):
    id: CapabilityId
    name: str
    description: str
    provider: str
    mode: str


class CapabilitiesResponse(BaseModel):
    capabilities: list[Capability]


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    session_id: str | None = None
    project_id: str | None = None


class ToolTrace(BaseModel):
    id: str = Field(default_factory=lambda: f"trace_{uuid4().hex[:10]}")
    tool: str
    status: Literal["pending", "running", "success", "error", "mock"]
    input_summary: str
    output_summary: str
    duration_ms: int = 0
    mode: str = "mock"


class ChatResponse(BaseModel):
    answer: str
    task_id: str
    session_id: str
    tool_traces: list[ToolTrace]
    model_provider: str = "minimax_mock"
    cc_mini_mode: str = "vendored_mock"


class Task(BaseModel):
    id: str
    title: str
    status: Literal["queued", "running", "completed", "failed"]
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    summary: str
    tool_traces: list[ToolTrace] = Field(default_factory=list)


class TasksResponse(BaseModel):
    tasks: list[Task]


class CapabilityRunRequest(BaseModel):
    prompt: str = Field(..., min_length=1)
    inputs: dict[str, Any] = Field(default_factory=dict)
    use_real_provider: bool = False


class CapabilityRunResponse(BaseModel):
    capability: str
    provider: str
    mode: str
    result: dict[str, Any]
    tool_traces: list[ToolTrace] = Field(default_factory=list)


class WebResearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    use_real_provider: bool = False


class WebResearchResponse(BaseModel):
    query: str
    provider: str
    mode: str
    results: list[dict[str, Any]]
    tool_traces: list[ToolTrace] = Field(default_factory=list)
