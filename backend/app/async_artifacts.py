from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import datetime, timezone
import time
from threading import Lock, Thread
from typing import Any, Literal

from backend.app.adapters.capability_engine.client import CapabilityEngineClient
from backend.app.config import Settings
from backend.app.schemas import Artifact, ConversationMessage, ToolTrace
from backend.app.storage import ConversationStore, task_store


AsyncArtifactKind = Literal["video_generation"]


@dataclass(frozen=True)
class AsyncArtifactTask:
    kind: AsyncArtifactKind
    provider_task_id: str
    session_id: str
    project_id: str | None
    parent_task_id: str
    prompt: str
    created_at: datetime


class AsyncArtifactMonitor:
    """Poll async generation tasks and append completed artifacts to their conversation."""

    def __init__(self, *, poll_interval_seconds: float = 20.0, max_runtime_seconds: float = 12 * 60 * 60) -> None:
        self.poll_interval_seconds = poll_interval_seconds
        self.max_runtime_seconds = max_runtime_seconds
        self._lock = Lock()
        self._active: set[str] = set()
        self._finished: set[str] = set()

    def schedule(self, tasks: list[AsyncArtifactTask], conversations: ConversationStore, settings: Settings) -> None:
        for task in tasks:
            key = self._key(task)
            with self._lock:
                if key in self._active or key in self._finished:
                    continue
                self._active.add(key)
            Thread(
                target=self._run,
                args=(task, conversations, settings, key),
                name=f"cittamind-async-artifact-{task.kind}-{task.provider_task_id}",
                daemon=True,
            ).start()

    def _run(self, task: AsyncArtifactTask, conversations: ConversationStore, settings: Settings, key: str) -> None:
        deadline = time.monotonic() + self.max_runtime_seconds
        try:
            while time.monotonic() < deadline:
                if self._conversation_has_artifact(conversations, task):
                    self._finish(key)
                    return

                result = self._query(task, settings)
                artifacts = _artifacts_from_result(result)
                if artifacts:
                    self._append_completed(conversations, task, artifacts)
                    self._finish(key)
                    return

                status = _result_status(result)
                if status in {"fail", "failed", "failure", "error"}:
                    self._append_failed(conversations, task)
                    self._finish(key)
                    return

                time.sleep(self.poll_interval_seconds)
        finally:
            with self._lock:
                self._active.discard(key)

    def _query(self, task: AsyncArtifactTask, settings: Settings) -> dict[str, Any]:
        client = CapabilityEngineClient(settings)
        if task.kind == "video_generation":
            return asyncio.run(client.query_video(task.provider_task_id, use_live_engine=True))
        raise ValueError(f"Unsupported async artifact task kind: {task.kind}")

    def _append_completed(self, conversations: ConversationStore, task: AsyncArtifactTask, artifacts: list[Artifact]) -> None:
        if self._conversation_has_artifact(conversations, task):
            return
        message = ConversationMessage(
            role="agent",
            content=_completed_text(task),
            artifacts=artifacts,
            task_id=task.provider_task_id,
        )
        conversations.append(task.session_id, message, task.project_id)
        task_store.add_completed(
            task_id=f"async_{task.provider_task_id}",
            title=_task_title(task),
            summary=message.content,
            traces=[
                ToolTrace(
                    tool=_query_tool_name(task),
                    status="success",
                    input_summary=task.provider_task_id,
                    output_summary=f"Generated {len(artifacts)} artifact(s)",
                    mode="production",
                )
            ],
        )

    def _append_failed(self, conversations: ConversationStore, task: AsyncArtifactTask) -> None:
        if self._conversation_has_status_message(conversations, task):
            return
        message = ConversationMessage(
            role="agent",
            content=_failed_text(task),
            task_id=task.provider_task_id,
        )
        conversations.append(task.session_id, message, task.project_id)

    def _conversation_has_artifact(self, conversations: ConversationStore, task: AsyncArtifactTask) -> bool:
        conversation = conversations.get(task.session_id)
        if conversation is None:
            return False
        for message in conversation.messages:
            if message.task_id == task.provider_task_id and message.artifacts:
                return True
            for artifact in message.artifacts:
                if task.provider_task_id in artifact.name or task.provider_task_id in artifact.url:
                    return True
        return False

    def _conversation_has_status_message(self, conversations: ConversationStore, task: AsyncArtifactTask) -> bool:
        conversation = conversations.get(task.session_id)
        if conversation is None:
            return False
        return any(message.task_id == task.provider_task_id for message in conversation.messages)

    def _finish(self, key: str) -> None:
        with self._lock:
            self._finished.add(key)

    @staticmethod
    def _key(task: AsyncArtifactTask) -> str:
        return f"{task.session_id}:{task.kind}:{task.provider_task_id}"


async_artifact_monitor = AsyncArtifactMonitor()


def build_async_artifact_task(
    tool_name: str,
    content: str,
    *,
    session_id: str,
    project_id: str | None,
    parent_task_id: str,
    prompt: str,
    existing: list[AsyncArtifactTask],
) -> AsyncArtifactTask | None:
    try:
        payload = _json_loads(content)
    except ValueError:
        return None
    task_id = str(payload.get("task_id") or "").strip()
    if not task_id or payload.get("artifacts"):
        return None

    capability = str(payload.get("capability") or "")
    if tool_name not in {"create_video", "query_video"} and capability not in {"video_generation", "video_query"}:
        return None

    if any(task.kind == "video_generation" and task.provider_task_id == task_id for task in existing):
        return None
    return AsyncArtifactTask(
        kind="video_generation",
        provider_task_id=task_id,
        session_id=session_id,
        project_id=project_id,
        parent_task_id=parent_task_id,
        prompt=prompt,
        created_at=datetime.now(timezone.utc),
    )


def recover_pending_async_artifacts(conversations: ConversationStore, settings: Settings) -> int:
    tasks: list[AsyncArtifactTask] = []
    for summary in conversations.list():
        conversation = conversations.get(summary.id)
        prompt = ""
        if conversation is not None:
            for message in reversed(conversation.messages):
                if message.role == "user":
                    prompt = message.content
                    break
        for content in _stored_tool_result_contents(conversations, summary.id):
            task = build_async_artifact_task(
                "",
                content,
                session_id=summary.id,
                project_id=summary.project_id,
                parent_task_id=f"recovered_{summary.id}",
                prompt=prompt,
                existing=tasks,
            )
            if task is not None and not async_artifact_monitor._conversation_has_artifact(conversations, task):
                tasks.append(task)
    async_artifact_monitor.schedule(tasks, conversations, settings)
    return len(tasks)


def _artifacts_from_result(result: dict[str, Any]) -> list[Artifact]:
    artifacts = result.get("artifacts")
    if not isinstance(artifacts, list):
        return []
    output: list[Artifact] = []
    for item in artifacts:
        try:
            output.append(Artifact.model_validate(item))
        except Exception:
            continue
    return output


def _stored_tool_result_contents(conversations: ConversationStore, session_id: str) -> list[str]:
    output: list[str] = []
    for raw in conversations.load_engine_messages(session_id):
        content = raw.get("content")
        if not isinstance(content, list):
            continue
        for block in content:
            if not isinstance(block, dict) or block.get("type") != "tool_result":
                continue
            rendered = block.get("content")
            if isinstance(rendered, str) and rendered:
                output.append(rendered)
    return output


def _json_loads(content: str) -> dict[str, Any]:
    import json

    payload = json.loads(content)
    if not isinstance(payload, dict):
        raise ValueError("Tool content is not a JSON object.")
    return payload


def _result_status(result: dict[str, Any]) -> str:
    raw = result.get("raw")
    if isinstance(raw, dict) and raw.get("status"):
        return str(raw["status"]).strip().lower()
    if result.get("status"):
        return str(result["status"]).strip().lower()
    return ""


def _completed_text(task: AsyncArtifactTask) -> str:
    if _looks_chinese(task.prompt):
        if task.kind == "video_generation":
            return "视频已生成完成，已自动附在下方。"
        return "生成任务已完成，结果已自动附在下方。"
    if task.kind == "video_generation":
        return "The video is ready and attached below."
    return "The generated result is ready and attached below."


def _failed_text(task: AsyncArtifactTask) -> str:
    if _looks_chinese(task.prompt):
        if task.kind == "video_generation":
            return "视频生成失败，请稍后重试。"
        return "生成任务失败，请稍后重试。"
    if task.kind == "video_generation":
        return "Video generation failed. Please try again later."
    return "Generation failed. Please try again later."


def _task_title(task: AsyncArtifactTask) -> str:
    if task.kind == "video_generation":
        return f"Video generation {task.provider_task_id}"
    return f"Async generation {task.provider_task_id}"


def _query_tool_name(task: AsyncArtifactTask) -> str:
    if task.kind == "video_generation":
        return "query_video"
    return "query_async_artifact"


def _looks_chinese(text: str) -> bool:
    return any("\u4e00" <= char <= "\u9fff" for char in text)
