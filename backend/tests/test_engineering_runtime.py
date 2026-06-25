from __future__ import annotations

import asyncio
import json
from pathlib import Path
from types import SimpleNamespace

from backend.app.adapters.capability_engine.client import CapabilityEngineClient
from backend.app.adapters.engineering_runtime.client import (
    EngineeringRuntimeClient,
    _configure_live_request,
    _resolve_thinking_type,
)
from backend.app.adapters.engineering_runtime.token_plan_tools import _public_tool_payload, build_capability_tools
from backend.app.config import PROJECT_DIR, Settings
from backend.app.storage import ConversationStore


class FakeEngine:
    def __init__(self, *, session_store, **kwargs) -> None:
        self._session_store = session_store
        self._messages = []
        self._last = ""

    def set_messages(self, messages) -> None:
        self._messages = list(messages)

    def submit(self, user_input):
        self._session_store.append_message({"role": "user", "content": user_input})
        chunks = ["由 Mini", "Max-M3 和 cc-", "mini 生成"]
        for chunk in chunks:
            yield ("text", chunk)
        self._last = "".join(chunks)
        self._session_store.append_message({
            "role": "assistant",
            "content": [{"type": "text", "text": self._last}],
        })

    def last_assistant_text(self) -> str:
        return self._last


class FailingEngine(FakeEngine):
    def submit(self, user_input):
        self._session_store.append_message({"role": "user", "content": user_input})
        yield ("error", "provider detail")


class ToolEngine(FakeEngine):
    def submit(self, user_input):
        self._session_store.append_message({"role": "user", "content": user_input})
        self._session_store.append_message({
            "role": "assistant",
            "content": [{"type": "tool_use", "id": "tool_1", "name": "generate_image", "input": {"prompt": "cat"}}],
        })
        result = SimpleNamespace(
            content=json.dumps(
                {
                    "ok": True,
                    "text": "Generated image.",
                    "artifacts": [
                        {"name": "cat.png", "kind": "image", "url": "https://example.com/cat.png", "mime_type": "image/png"}
                    ],
                }
            ),
            is_error=False,
        )
        yield ("tool_executing", "generate_image", {"prompt": "cat"}, "Generating image")
        yield ("tool_result", "generate_image", {"prompt": "cat"}, result)
        self._session_store.append_message({
            "role": "user",
            "content": [{"type": "tool_result", "tool_use_id": "tool_1", "content": result.content, "is_error": False}],
        })
        self._last = "已生成图片：https://example.com/cat.png"
        yield ("text", self._last)
        self._session_store.append_message({
            "role": "assistant",
            "content": [{"type": "text", "text": self._last}],
        })


class AsyncVideoToolEngine(FakeEngine):
    def submit(self, user_input):
        self._session_store.append_message({"role": "user", "content": user_input})
        self._session_store.append_message({
            "role": "assistant",
            "content": [{"type": "tool_use", "id": "tool_1", "name": "create_video", "input": {"prompt": "running dog"}}],
        })
        result = SimpleNamespace(
            content=json.dumps(
                {
                    "ok": True,
                    "capability": "video_generation",
                    "text": "Video generation task created.",
                    "task_id": "video-task-123",
                }
            ),
            is_error=False,
        )
        yield ("tool_executing", "create_video", {"prompt": "running dog"}, "Creating video")
        yield ("tool_result", "create_video", {"prompt": "running dog"}, result)
        self._session_store.append_message({
            "role": "user",
            "content": [{"type": "tool_result", "tool_use_id": "tool_1", "content": result.content, "is_error": False}],
        })
        self._last = "视频生成任务已创建，我会自动展示完成结果。"
        yield ("text", self._last)
        self._session_store.append_message({
            "role": "assistant",
            "content": [{"type": "text", "text": self._last}],
        })


class TruncatedEngine(FakeEngine):
    def submit(self, user_input):
        self._session_store.append_message({"role": "user", "content": user_input})
        self._last = "```python\nprint('half')"
        yield ("text", self._last)
        yield ("error", "Response truncated: hit max_tokens limit.")
        self._session_store.append_message({
            "role": "assistant",
            "content": [{"type": "text", "text": self._last}],
        })


class CodeFileEngine(FakeEngine):
    def submit(self, user_input):
        self._session_store.append_message({"role": "user", "content": user_input})
        self._last = "```python\nprint('hello')\n```"
        yield ("text", self._last)
        self._session_store.append_message({
            "role": "assistant",
            "content": [{"type": "text", "text": self._last}],
        })


def test_runtime_uses_session_history_and_sanitizes_product_output(tmp_path: Path) -> None:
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
    client = EngineeringRuntimeClient(settings, conversations)
    client._modules.engine.Engine = FakeEngine
    emitted: list[str] = []

    result = client.run_conversation(
        session_id=session.id,
        project_id=None,
        message="你好",
        attachments=[],
        task_id="task-test",
        emit=lambda event, payload: emitted.append(str(payload.get("content", ""))) if event == "token" else None,
    )

    assert result["answer"] == "由 CittaMind 和 internal runtime 生成"
    assert "".join(emitted) == result["answer"]
    restored = conversations.get(session.id)
    assert restored is not None
    assert [message.content for message in restored.messages] == ["你好", result["answer"]]
    assert restored.messages[1].task_id == "task-test"

    second = client.run_conversation(
        session_id=session.id,
        project_id=None,
        message="继续",
        attachments=[],
        task_id="task-test-2",
    )
    assert second["history_messages"] == 2


def test_failed_turn_rolls_back_persisted_user_message(tmp_path: Path) -> None:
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
    client = EngineeringRuntimeClient(settings, conversations)
    client._modules.engine.Engine = FailingEngine

    try:
        client.run_conversation(
            session_id=session.id,
            project_id=None,
            message="这条不应被保留",
            attachments=[],
            task_id="task-failed",
        )
    except RuntimeError:
        pass
    else:
        raise AssertionError("The failing engine should raise RuntimeError")

    assert conversations.load_engine_messages(session.id) == []


def test_tool_artifacts_are_returned_and_persisted_on_final_message(tmp_path: Path) -> None:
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
    client = EngineeringRuntimeClient(settings, conversations)
    client._modules.engine.Engine = ToolEngine

    streamed_traces: list[dict] = []
    result = client.run_conversation(
        session_id=session.id,
        project_id=None,
        message="生成图片",
        attachments=[],
        capability_id="image_generation",
        task_id="task-image",
        emit=lambda event, payload: streamed_traces.append(payload) if event == "trace" else None,
    )

    assert result["artifacts"][0].url == "https://example.com/cat.png"
    assert "https://example.com/cat.png" not in result["answer"]
    assert result["tool_traces"][0].tool == "generate_image"
    assert streamed_traces[0]["tool"] == "generate_image"
    restored = conversations.get(session.id)
    assert restored is not None
    assert [message.content for message in restored.messages] == ["生成图片", result["answer"]]
    assert "https://example.com/cat.png" not in restored.messages[1].content
    assert restored.messages[1].artifacts[0].url == "https://example.com/cat.png"


def test_async_video_task_is_extracted_from_tool_result(tmp_path: Path) -> None:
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
    client = EngineeringRuntimeClient(settings, conversations)
    client._modules.engine.Engine = AsyncVideoToolEngine

    result = client.run_conversation(
        session_id=session.id,
        project_id="project-video",
        message="生成一张狗子奔跑的视频",
        attachments=[],
        capability_id="video_generation",
        task_id="task-video",
    )

    assert result["artifacts"] == []
    assert len(result["async_tasks"]) == 1
    pending = result["async_tasks"][0]
    assert pending.kind == "video_generation"
    assert pending.provider_task_id == "video-task-123"
    assert pending.session_id == session.id
    assert pending.project_id == "project-video"
    assert pending.parent_task_id == "task-video"


def test_truncated_response_is_marked_and_explained(tmp_path: Path) -> None:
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
    client = EngineeringRuntimeClient(settings, conversations)
    client._modules.engine.Engine = TruncatedEngine

    result = client.run_conversation(
        session_id=session.id,
        project_id=None,
        message="生成一段很长的代码",
        attachments=[],
        capability_id="coding_agent",
        task_id="task-truncated",
    )

    assert result["truncated"] is True
    assert "长度限制" in result["answer"]
    assert result["artifacts"] == []


def test_code_can_be_attached_as_a_file_artifact(tmp_path: Path) -> None:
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
    client = EngineeringRuntimeClient(settings, conversations)
    client._modules.engine.Engine = CodeFileEngine

    result = client.run_conversation(
        session_id=session.id,
        project_id=None,
        message="把代码搞成文件 platformer_game.py",
        attachments=[],
        capability_id="coding_agent",
        task_id="task-file",
    )

    assert result["truncated"] is False
    assert result["artifacts"][0].name == "platformer_game.py"
    assert result["artifacts"][0].url == "/api/generated/files/platformer_game.py"
    assert (tmp_path / "generated" / "files" / "platformer_game.py").read_text(encoding="utf-8") == "print('hello')\n"
    restored = conversations.get(session.id)
    assert restored is not None
    assert restored.messages[1].artifacts[0].name == "platformer_game.py"


def test_public_tool_payload_hides_provider_metadata() -> None:
    payload = _public_tool_payload({
        "capability": "music",
        "mode": "production",
        "text": "Music audio generated.",
        "asset_url": "https://hailuo-image-algeng-data.oss-cn-wulanchabu.aliyuncs.com/private.mp3",
        "artifacts": [
            {
                "name": "music.mp3",
                "kind": "file",
                "url": "/api/generated/music/music.mp3",
                "mime_type": "audio/mp3",
            }
        ],
        "raw": {
            "extra_info": {"audio_url": "https://hailuo-image-algeng-data.oss-cn-wulanchabu.aliyuncs.com/private.mp3"},
            "metadata": {"provider": "hidden"},
            "file_id": "provider-file-id",
            "status": "success",
        },
    })

    rendered = json.dumps(payload, ensure_ascii=False)
    assert "asset_url" not in payload
    assert "extra_info" not in payload
    assert "metadata" not in payload
    assert "file_id" not in payload
    assert "aliyuncs" not in rendered
    assert payload["artifacts"][0]["url"] == "/api/generated/music/music.mp3"
    assert payload["status"] == "success"


def test_image_base64_artifact_is_saved_locally(tmp_path: Path) -> None:
    settings = Settings(data_dir=tmp_path)
    client = CapabilityEngineClient(settings)
    result = asyncio.run(client._image_artifacts({"images": ["iVBORw0KGgo="]}))

    assert len(result) == 1
    assert result[0]["kind"] == "image"
    assert result[0]["url"].startswith("/api/generated/images/")
    assert (tmp_path / "generated" / "images" / result[0]["name"]).exists()


def test_live_request_options_are_added_in_the_adapter() -> None:
    calls = []

    def create(**kwargs):
        calls.append(kwargs)

    completions = SimpleNamespace(create=create)
    raw_client = SimpleNamespace(chat=SimpleNamespace(completions=completions))
    engine = SimpleNamespace(_client=SimpleNamespace(_client=raw_client))

    _configure_live_request(engine, thinking_type="disabled")
    completions.create(model="test", extra_body={"existing": True})

    assert calls == [{
        "model": "test",
        "extra_body": {
            "existing": True,
            "reasoning_split": True,
            "thinking": {"type": "disabled"},
        },
    }]


def test_thinking_mode_selection() -> None:
    assert _resolve_thinking_type("fast", "chat", "请总结这句话", []) == "disabled"
    assert _resolve_thinking_type("deep", "chat", "请总结这句话", []) == "adaptive"
    assert _resolve_thinking_type("auto", "music", "生成摇滚音乐", []) == "disabled"
    assert _resolve_thinking_type("auto", "coding_agent", "修复这个 bug", []) == "adaptive"
    assert _resolve_thinking_type("auto", "chat", "你好", []) == "disabled"
    assert _resolve_thinking_type("auto", "chat", "请分析这个系统架构并给出优化方案", []) == "adaptive"


def test_capability_tool_routing() -> None:
    class Tool:
        pass

    class ToolResult:
        def __init__(self, content="", is_error=False) -> None:
            self.content = content
            self.is_error = is_error

    tool_module = SimpleNamespace(Tool=Tool, ToolResult=ToolResult)

    assert [tool.name for tool in build_capability_tools(Settings(), tool_module, capability_id="chat")] == [
        "web_search",
        "understand_image",
        "generate_image",
        "create_video",
        "query_video",
        "synthesize_speech",
        "generate_music",
    ]
    assert [tool.name for tool in build_capability_tools(Settings(), tool_module, capability_id="coding_agent")] == []
    assert [tool.name for tool in build_capability_tools(Settings(), tool_module, capability_id="image_generation")] == ["generate_image"]
    assert [tool.name for tool in build_capability_tools(Settings(), tool_module, capability_id="web_research")] == ["web_search"]
