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
    live_engine_available: bool
    engine_mode: str
    runtime_mode: str = "sandbox"


class Capability(BaseModel):
    id: CapabilityId
    name: str
    description: str
    engine: str
    mode: str


class CapabilitiesResponse(BaseModel):
    capabilities: list[Capability]


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    session_id: str | None = None
    project_id: str | None = None
    attachments: list["Attachment"] = Field(default_factory=list)
    capability_id: CapabilityId | None = None


class Attachment(BaseModel):
    id: str
    name: str
    url: str
    mime_type: str = "application/octet-stream"
    size: int = 0


class Artifact(BaseModel):
    name: str
    kind: Literal["file", "image", "link", "data"] = "file"
    url: str
    mime_type: str = "application/octet-stream"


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
    artifacts: list[Artifact] = Field(default_factory=list)
    engine_mode: str = "sandbox"
    runtime_mode: str = "sandbox"


class ConversationMessage(BaseModel):
    id: str = Field(default_factory=lambda: f"message_{uuid4().hex[:10]}")
    role: Literal["user", "agent"]
    content: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    attachments: list[Attachment] = Field(default_factory=list)
    artifacts: list[Artifact] = Field(default_factory=list)
    task_id: str | None = None


class Conversation(BaseModel):
    id: str = Field(default_factory=lambda: f"session_{uuid4().hex[:10]}")
    title: str = "新对话"
    project_id: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    messages: list[ConversationMessage] = Field(default_factory=list)


class ConversationSummary(BaseModel):
    id: str
    title: str
    project_id: str | None = None
    created_at: datetime
    updated_at: datetime
    message_count: int = 0


class ConversationsResponse(BaseModel):
    conversations: list[ConversationSummary]


class CreateConversationRequest(BaseModel):
    title: str = "新对话"
    project_id: str | None = None


class UpdateConversationRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=120)


class AppendConversationMessageRequest(BaseModel):
    role: Literal["user", "agent"]
    content: str
    attachments: list[Attachment] = Field(default_factory=list)
    artifacts: list[Artifact] = Field(default_factory=list)
    task_id: str | None = None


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
    use_live_engine: bool = False


class CapabilityRunResponse(BaseModel):
    capability: str
    engine: str
    mode: str
    result: dict[str, Any]
    tool_traces: list[ToolTrace] = Field(default_factory=list)


class WebResearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    use_live_engine: bool = False


class WebResearchResponse(BaseModel):
    query: str
    engine: str
    mode: str
    results: list[dict[str, Any]]
    tool_traces: list[ToolTrace] = Field(default_factory=list)
