from __future__ import annotations

from datetime import datetime, timezone
import json
import time
from pathlib import Path

from backend.app.async_artifacts import AsyncArtifactMonitor, AsyncArtifactTask, recover_pending_async_artifacts
from backend.app.adapters.capability_engine.client import CapabilityEngineClient
from backend.app.config import PROJECT_DIR, Settings
from backend.app.schemas import ConversationMessage
from backend.app.storage import ConversationStore


def test_async_artifact_monitor_appends_completed_video(monkeypatch, tmp_path: Path) -> None:
    settings = Settings(
        engine_api_key="test-key",
        engine_base_url="https://example.invalid/v1",
        engine_default_model="test-model",
        live_engine_enabled=True,
        local_runtime_path=PROJECT_DIR / "vendor",
        data_dir=tmp_path,
    )
    conversations = ConversationStore(settings)
    session = conversations.create()

    async def fake_query_video(self, task_id: str, *, use_live_engine: bool = False):
        return {
            "capability": "video_query",
            "mode": "production",
            "task_id": task_id,
            "raw": {"status": "Success"},
            "artifacts": [
                {
                    "name": f"video-{task_id}.mp4",
                    "kind": "file",
                    "url": f"/api/generated/video/video-{task_id}.mp4",
                    "mime_type": "video/mp4",
                }
            ],
        }

    monkeypatch.setattr(CapabilityEngineClient, "query_video", fake_query_video)

    monitor = AsyncArtifactMonitor(poll_interval_seconds=0.01, max_runtime_seconds=1)
    monitor.schedule([
        AsyncArtifactTask(
            kind="video_generation",
            provider_task_id="video-task-456",
            session_id=session.id,
            project_id=None,
            parent_task_id="task-parent",
            prompt="生成一张狗子奔跑的视频",
            created_at=datetime.now(timezone.utc),
        )
    ], conversations, settings)

    deadline = time.monotonic() + 1
    restored = conversations.get(session.id)
    while time.monotonic() < deadline:
        restored = conversations.get(session.id)
        if restored and restored.messages:
            break
        time.sleep(0.01)

    assert restored is not None
    assert len(restored.messages) == 1
    assert restored.messages[0].role == "agent"
    assert "视频已生成完成" in restored.messages[0].content
    assert restored.messages[0].task_id == "video-task-456"
    assert restored.messages[0].artifacts[0].mime_type == "video/mp4"

    monitor.schedule([
        AsyncArtifactTask(
            kind="video_generation",
            provider_task_id="video-task-456",
            session_id=session.id,
            project_id=None,
            parent_task_id="task-parent",
            prompt="生成一张狗子奔跑的视频",
            created_at=datetime.now(timezone.utc),
        )
    ], conversations, settings)
    time.sleep(0.05)

    restored = conversations.get(session.id)
    assert restored is not None
    assert len(restored.messages) == 1


def test_recover_pending_async_artifacts_scans_stored_tool_results(monkeypatch, tmp_path: Path) -> None:
    settings = Settings(
        engine_api_key="test-key",
        engine_base_url="https://example.invalid/v1",
        engine_default_model="test-model",
        live_engine_enabled=True,
        local_runtime_path=PROJECT_DIR / "vendor",
        data_dir=tmp_path,
    )
    conversations = ConversationStore(settings)
    session = conversations.create()
    conversations.append(session.id, ConversationMessage(role="user", content="生成一张狗子奔跑的视频"))
    store = conversations.open_engine_store(session.id)
    store.append_message({
        "role": "assistant",
        "content": [{"type": "tool_use", "id": "tool_1", "name": "create_video", "input": {"prompt": "running dog"}}],
    })
    store.append_message({
        "role": "user",
        "content": [{
            "type": "tool_result",
            "tool_use_id": "tool_1",
            "content": json.dumps({
                "ok": True,
                "capability": "video_generation",
                "task_id": "video-task-789",
                "text": "Video generation task created.",
            }),
            "is_error": False,
        }],
    })

    async def fake_query_video(self, task_id: str, *, use_live_engine: bool = False):
        return {
            "capability": "video_query",
            "mode": "production",
            "task_id": task_id,
            "raw": {"status": "Success"},
            "artifacts": [
                {
                    "name": f"video-{task_id}.mp4",
                    "kind": "file",
                    "url": f"/api/generated/video/video-{task_id}.mp4",
                    "mime_type": "video/mp4",
                }
            ],
        }

    monkeypatch.setattr(CapabilityEngineClient, "query_video", fake_query_video)

    assert recover_pending_async_artifacts(conversations, settings) >= 1

    deadline = time.monotonic() + 1
    restored = conversations.get(session.id)
    while time.monotonic() < deadline:
        restored = conversations.get(session.id)
        if restored and any(message.task_id == "video-task-789" and message.artifacts for message in restored.messages):
            break
        time.sleep(0.01)

    assert restored is not None
    completed = [message for message in restored.messages if message.task_id == "video-task-789"]
    assert len(completed) == 1
    assert completed[0].artifacts[0].url == "/api/generated/video/video-video-task-789.mp4"
