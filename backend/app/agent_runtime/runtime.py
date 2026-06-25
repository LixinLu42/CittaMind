from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from queue import Empty, Queue
from threading import Thread
from uuid import uuid4

from backend.app.adapters.engineering_runtime.client import EngineeringRuntimeClient
from backend.app.agent_runtime.session import resolve_session
from backend.app.agent_runtime.tool_router import ToolRouter
from backend.app.async_artifacts import async_artifact_monitor
from backend.app.config import Settings
from backend.app.schemas import Attachment, ChatRequest, ChatResponse, ThinkingMode, ToolTrace
from backend.app.storage import get_conversation_store, task_store
from backend.app.usage import UsageLimitError, UsageTracker


ProgressCallback = Callable[[str, dict[str, object]], Awaitable[None]]
class AgentRuntime:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.conversations = get_conversation_store()
        self.engineering_runtime = EngineeringRuntimeClient(settings, self.conversations)
        self.tools = ToolRouter()

    async def chat(self, request: ChatRequest, progress: ProgressCallback | None = None) -> ChatResponse:
        session = resolve_session(request.session_id, request.project_id)
        conversation = self.conversations.ensure(session.id, session.project_id)
        task_id = f"task_{uuid4().hex[:10]}"
        traces: list[ToolTrace] = []

        if progress:
            await progress("status", {"stage": "planning", "status": "running"})

        context_trace = self.tools.trace(
            "conversation_context",
            "Restore conversation context",
            f"Loaded {len(conversation.messages)} previous messages",
            mode="production",
        )
        traces.append(context_trace)
        if progress:
            await progress("trace", context_trace.model_dump(mode="json"))
            await progress("status", {"stage": "executing", "status": "running"})

        usage_tracker = UsageTracker(self.settings)
        reservation = usage_tracker.reserve(
            request=request,
            conversation_messages=conversation.messages,
            session_id=session.id,
            task_id=task_id,
        )

        if progress:
            await progress("status", {"stage": "responding", "status": "running"})

        try:
            engine_result = await self._run_conversation_threaded(
                session_id=session.id,
                project_id=session.project_id,
                message=request.message,
                attachments=request.attachments,
                capability_id=request.capability_id,
                thinking_mode=request.thinking_mode,
                task_id=task_id,
                progress=progress,
            )
        except UsageLimitError:
            usage_tracker.release(reservation)
            raise
        except Exception as exc:
            usage_tracker.release(reservation)
            raise RuntimeError("智能服务暂时不可用，请稍后重试。") from exc

        answer = str(engine_result["answer"])
        engine_trace = self.tools.trace(
            "response_generation",
            "Generate the assistant response",
            "Response completed",
            mode=str(engine_result["mode"]),
        )
        for trace in engine_result.get("tool_traces", []):
            if isinstance(trace, ToolTrace):
                traces.append(trace)
        traces.append(engine_trace)
        if progress:
            await progress("trace", engine_trace.model_dump(mode="json"))

        task_store.add_completed(
            task_id=task_id,
            title=request.message[:80],
            summary=answer,
            traces=traces,
        )
        usage_quota = usage_tracker.settle(
            reservation,
            request=request,
            engine_result=engine_result,
            answer=answer,
            traces=traces,
        )
        async_artifact_monitor.schedule(
            list(engine_result.get("async_tasks", [])),
            self.conversations,
            self.settings,
        )

        return ChatResponse(
            answer=answer,
            task_id=task_id,
            session_id=session.id,
            tool_traces=traces,
            artifacts=list(engine_result.get("artifacts", [])),
            engine_mode=str(engine_result["mode"]),
            runtime_mode="production",
            truncated=bool(engine_result.get("truncated", False)),
            usage_quota=usage_quota,
        )

    async def _run_conversation_threaded(
        self,
        *,
        session_id: str,
        project_id: str | None,
        message: str,
        attachments: list[Attachment],
        capability_id: str | None,
        thinking_mode: ThinkingMode,
        task_id: str,
        progress: ProgressCallback | None,
    ) -> dict[str, object]:
        queue: Queue[tuple[str, dict[str, object] | None]] = Queue()
        result: dict[str, object] = {}
        error: list[BaseException] = []

        def emit(event: str, payload: dict[str, object]) -> None:
            queue.put((event, payload))

        def worker() -> None:
            try:
                result.update(
                    self.engineering_runtime.run_conversation(
                        session_id=session_id,
                        project_id=project_id,
                        message=message,
                        attachments=attachments,
                        capability_id=capability_id,
                        thinking_mode=thinking_mode,
                        task_id=task_id,
                        emit=emit,
                    )
                )
            except BaseException as exc:
                error.append(exc)
            finally:
                queue.put(("_done", None))

        Thread(target=worker, name=f"cittamind-{session_id}", daemon=True).start()
        while True:
            try:
                event, payload = queue.get_nowait()
            except Empty:
                await asyncio.sleep(0.01)
                continue
            if event == "_done":
                break
            if progress and payload is not None:
                await progress(event, payload)

        if error:
            raise error[0]
        return result
