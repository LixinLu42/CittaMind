from __future__ import annotations

import asyncio
import json

import httpx

from backend.app.config import PROJECT_DIR, get_settings
from backend.app.storage import get_conversation_store


class FakeEngine:
    def __init__(self, *, session_store, **kwargs) -> None:
        self._session_store = session_store
        self._last = ""

    def set_messages(self, messages) -> None:
        self._messages = list(messages)

    def submit(self, user_input):
        self._session_store.append_message({"role": "user", "content": user_input})
        for chunk in ("你好，", "这是连续的流式回复。"):
            self._last += chunk
            yield ("text", chunk)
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


def test_chat_stream_persists_one_native_session(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("CITTAMIND_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("CITTAMIND_LOCAL_RUNTIME_PATH", str(PROJECT_DIR / "vendor"))
    monkeypatch.setenv("CITTAMIND_ENGINE_API_KEY", "test-key")
    monkeypatch.setenv("CITTAMIND_ENGINE_BASE_URL", "https://example.invalid/v1")
    monkeypatch.setenv("CITTAMIND_ENGINE_DEFAULT_MODEL", "test-model")
    monkeypatch.setenv("CITTAMIND_ENABLE_LIVE_ENGINE", "true")
    get_settings.cache_clear()
    get_conversation_store.cache_clear()

    from backend.app.main import app

    store = get_conversation_store()
    store._modules.engine.Engine = FakeEngine

    async def scenario() -> None:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            login = await client.post("/api/auth/login", json={"username": "meta123", "password": "meta123"})
            assert login.status_code == 200
            created = (await client.post("/api/conversations", json={"title": "新对话"})).json()
            response = await client.post(
                "/api/chat/stream",
                json={"message": "你好", "session_id": created["id"], "attachments": []},
            )

            assert response.status_code == 200
            frames = [frame for frame in response.text.split("\n\n") if frame]
            token_text = ""
            complete = None
            for frame in frames:
                event = next(line[7:] for line in frame.splitlines() if line.startswith("event: "))
                payload = json.loads(next(line[6:] for line in frame.splitlines() if line.startswith("data: ")))
                if event == "token":
                    token_text += payload["content"]
                elif event == "complete":
                    complete = payload

            assert token_text == "你好，这是连续的流式回复。"
            assert complete is not None and complete["answer"] == token_text
            restored = (await client.get(f"/api/conversations/{created['id']}")).json()
            assert [message["content"] for message in restored["messages"]] == ["你好", token_text]

    asyncio.run(scenario())


def test_chat_stream_failure_keeps_visible_turn(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("CITTAMIND_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("CITTAMIND_LOCAL_RUNTIME_PATH", str(PROJECT_DIR / "vendor"))
    monkeypatch.setenv("CITTAMIND_ENGINE_API_KEY", "test-key")
    monkeypatch.setenv("CITTAMIND_ENGINE_BASE_URL", "https://example.invalid/v1")
    monkeypatch.setenv("CITTAMIND_ENGINE_DEFAULT_MODEL", "test-model")
    monkeypatch.setenv("CITTAMIND_ENABLE_LIVE_ENGINE", "true")
    get_settings.cache_clear()
    get_conversation_store.cache_clear()

    from backend.app.main import app

    store = get_conversation_store()
    store._modules.engine.Engine = FailingEngine

    async def scenario() -> None:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            login = await client.post("/api/auth/login", json={"username": "meta123", "password": "meta123"})
            assert login.status_code == 200
            created = (await client.post("/api/conversations", json={"title": "新对话"})).json()
            response = await client.post(
                "/api/chat/stream",
                json={"message": "生成一张小猫玩耍的视频", "session_id": created["id"], "attachments": []},
            )

            assert response.status_code == 200
            assert "event: error" in response.text
            assert "智能服务暂时不可用，请稍后重试。" in response.text
            restored = (await client.get(f"/api/conversations/{created['id']}")).json()
            assert [message["content"] for message in restored["messages"]] == [
                "生成一张小猫玩耍的视频",
                "智能服务暂时不可用，请稍后重试。",
            ]

    asyncio.run(scenario())


def test_chat_stream_sends_keepalive_while_waiting(monkeypatch) -> None:
    from backend.app.routes import chat as chat_route
    from backend.app.schemas import ChatResponse

    class SlowRuntime:
        def __init__(self, *args, **kwargs) -> None:
            pass

        async def chat(self, request, progress=None) -> ChatResponse:
            await asyncio.sleep(0.03)
            return ChatResponse(
                answer="完成",
                task_id="task_keepalive",
                session_id=request.session_id,
                tool_traces=[],
                artifacts=[],
                engine_mode="test",
                runtime_mode="test",
            )

    monkeypatch.setattr(chat_route, "SSE_KEEPALIVE_SECONDS", 0.01)
    monkeypatch.setattr(chat_route, "AgentRuntime", SlowRuntime)

    async def scenario() -> None:
        from backend.app.main import app

        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            login = await client.post("/api/auth/login", json={"username": "meta123", "password": "meta123"})
            assert login.status_code == 200
            response = await client.post(
                "/api/chat/stream",
                json={"message": "慢一点", "session_id": "session_keepalive", "attachments": []},
            )

            assert response.status_code == 200
            assert ": keepalive" in response.text
            assert "event: complete" in response.text

    asyncio.run(scenario())
