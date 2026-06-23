from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path

from backend.app.config import PROJECT_DIR, Settings
from backend.app.schemas import ConversationMessage
from backend.app.storage import ConversationStore, LEGACY_PLACEHOLDER


def settings_for(tmp_path: Path) -> Settings:
    return Settings(
        engine_default_model="test-model",
        local_runtime_path=PROJECT_DIR / "vendor",
        data_dir=tmp_path,
    )


def test_session_store_is_the_conversation_source(tmp_path: Path) -> None:
    settings = settings_for(tmp_path)
    store = ConversationStore(settings)
    created = store.create("新对话", "project-1")

    store.append(created.id, ConversationMessage(role="user", content="第一条消息"), "project-1")
    store.append(created.id, ConversationMessage(role="agent", content="第一条回复", task_id="task-1"))

    restored = ConversationStore(settings).get(created.id)
    assert restored is not None
    assert restored.title == "第一条消息"
    assert restored.project_id == "project-1"
    assert [message.content for message in restored.messages] == ["第一条消息", "第一条回复"]
    assert restored.messages[1].task_id == "task-1"
    assert len(store.load_engine_messages(created.id)) == 2
    assert list((tmp_path / "sessions").rglob(f"{created.id}.jsonl"))
    assert not (tmp_path / "conversations.json").exists()


def test_legacy_json_migration_is_idempotent(tmp_path: Path) -> None:
    now = datetime.now(timezone.utc).isoformat()
    legacy = [
        {
            "id": "session_legacy",
            "title": "旧会话",
            "project_id": None,
            "created_at": now,
            "updated_at": now,
            "messages": [
                {"id": "message_user", "role": "user", "content": "你好", "created_at": now},
                {"id": "message_bad", "role": "agent", "content": LEGACY_PLACEHOLDER, "created_at": now},
                {"id": "message_agent", "role": "agent", "content": "你好，有什么可以帮你？", "created_at": now},
            ],
        }
    ]
    (tmp_path / "conversations.json").write_text(json.dumps(legacy, ensure_ascii=False), encoding="utf-8")

    first = ConversationStore(settings_for(tmp_path))
    second = ConversationStore(settings_for(tmp_path))
    restored = second.get("session_legacy")

    assert restored is not None
    assert [message.id for message in restored.messages] == ["message_user", "message_agent"]
    assert len(first.load_engine_messages("session_legacy")) == 2
    assert (tmp_path / ".conversations-json-migrated-v1").exists()
