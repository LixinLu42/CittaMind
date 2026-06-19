from __future__ import annotations

from uuid import uuid4

from backend.app.adapters.capability_engine.client import CapabilityEngineClient
from backend.app.adapters.engineering_runtime.client import EngineeringRuntimeClient
from backend.app.agent_runtime.session import resolve_session
from backend.app.agent_runtime.tool_router import ToolRouter
from backend.app.config import Settings
from backend.app.schemas import ChatRequest, ChatResponse, ToolTrace
from backend.app.storage import task_store


class AgentRuntime:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.capability_engine = CapabilityEngineClient(settings)
        self.engineering_runtime = EngineeringRuntimeClient(settings)
        self.tools = ToolRouter()

    async def chat(self, request: ChatRequest) -> ChatResponse:
        session = resolve_session(request.session_id, request.project_id)
        task_id = f"task_{uuid4().hex[:10]}"
        traces: list[ToolTrace] = []

        runtime_result = await self.engineering_runtime.run_task(
            request.message,
            context={"session_id": session.id, "project_id": session.project_id},
        )
        traces.append(
            self.tools.trace(
                "runtime_planner",
                "Prepare local execution boundary",
                runtime_result["summary"],
                mode="sandbox",
            )
        )

        engine_result = await self.capability_engine.chat(request.message)
        traces.append(
            self.tools.trace(
                "conversation_engine",
                "Route chat prompt through the intelligence engine",
                engine_result.get("text") or engine_result.get("note") or "Sandbox response generated",
                mode=engine_result["mode"],
            )
        )

        if self._looks_like_research(request.message):
            research_result = await self.capability_engine.web_research(request.message)
            traces.append(
                self.tools.trace(
                    "web_research",
                    "Detect research intent",
                    research_result["results"][0]["snippet"],
                    mode=research_result["mode"],
                )
            )

        answer = (
            "CittaMind has completed the local orchestration flow for your request. "
            "The workspace routed the task through planning, capability execution, and tool tracing."
        )
        task_store.add_completed(
            task_id=task_id,
            title=request.message[:80],
            summary=answer,
            traces=traces,
        )

        return ChatResponse(
            answer=answer,
            task_id=task_id,
            session_id=session.id,
            tool_traces=traces,
            engine_mode=engine_result["mode"],
            runtime_mode=runtime_result["mode"],
        )

    @staticmethod
    def _looks_like_research(message: str) -> bool:
        lowered = message.lower()
        return any(token in lowered for token in ("search", "research", "web", "网页", "搜索"))
