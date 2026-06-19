from __future__ import annotations

from uuid import uuid4

from backend.app.adapters.cc_mini.client import CcMiniClient
from backend.app.adapters.minimax.client import MiniMaxClient
from backend.app.agent_runtime.session import resolve_session
from backend.app.agent_runtime.tool_router import ToolRouter
from backend.app.config import Settings
from backend.app.schemas import ChatRequest, ChatResponse, ToolTrace
from backend.app.storage import task_store


class AgentRuntime:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.minimax = MiniMaxClient(settings)
        self.cc_mini = CcMiniClient(settings)
        self.tools = ToolRouter()

    async def chat(self, request: ChatRequest) -> ChatResponse:
        session = resolve_session(request.session_id, request.project_id)
        task_id = f"task_{uuid4().hex[:10]}"
        traces: list[ToolTrace] = []

        cc_result = await self.cc_mini.run_task(
            request.message,
            context={"session_id": session.id, "project_id": session.project_id},
        )
        traces.append(
            self.tools.trace(
                "cc_mini_wrapper",
                "Prepare vendored cc-mini execution boundary",
                cc_result["summary"],
                mode="mock",
            )
        )

        minimax_result = await self.minimax.chat(request.message)
        traces.append(
            self.tools.trace(
                "minimax_chat",
                "Route chat prompt through MiniMax adapter",
                minimax_result.get("text") or minimax_result.get("note") or "Mock response generated",
                mode=minimax_result["mode"],
            )
        )

        if self._looks_like_research(request.message):
            research_result = await self.minimax.web_research(request.message)
            traces.append(
                self.tools.trace(
                    "web_research",
                    "Detect research intent",
                    research_result["results"][0]["snippet"],
                    mode=research_result["mode"],
                )
            )

        answer = (
            "CittaMind local MVP handled your request through the Agent Runtime. "
            "cc-mini is isolated behind the vendored wrapper, and MiniMax capability routing is ready."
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
            model_provider="minimax_mock",
            cc_mini_mode=cc_result["mode"],
        )

    @staticmethod
    def _looks_like_research(message: str) -> bool:
        lowered = message.lower()
        return any(token in lowered for token in ("search", "research", "web", "网页", "搜索"))
