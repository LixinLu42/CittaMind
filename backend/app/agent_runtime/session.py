from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import uuid4


@dataclass
class AgentSession:
    id: str = field(default_factory=lambda: f"session_{uuid4().hex[:10]}")
    project_id: str | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


def resolve_session(session_id: str | None, project_id: str | None = None) -> AgentSession:
    return AgentSession(id=session_id or f"session_{uuid4().hex[:10]}", project_id=project_id)
