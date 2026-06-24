from __future__ import annotations

import base64
from collections import OrderedDict
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import dataclass
from datetime import datetime, timezone
from functools import lru_cache
import hashlib
import json
from pathlib import Path
from threading import RLock
from typing import Any, Iterator
from uuid import uuid4

from backend.app.adapters.engineering_runtime.cc_mini_bridge import load_cc_mini
from backend.app.config import Settings, get_settings
from backend.app.public_output import remove_artifact_links, sanitize_public_text
from backend.app.schemas import (
    Artifact,
    Attachment,
    Conversation,
    ConversationMessage,
    ConversationSummary,
    Task,
    ToolTrace,
)


LEGACY_PLACEHOLDER = (
    "CittaMind has completed the local orchestration flow for your request. "
    "The workspace routed the task through planning, capability execution, and tool tracing."
)
_WEB_META_BLOCK = "cittamind_meta"
_DEFAULT_TITLES = {"", "新对话", "New conversation", "(untitled)"}


class InMemoryTaskStore:
    def __init__(self) -> None:
        self._tasks: OrderedDict[str, Task] = OrderedDict()

    def add_completed(self, task_id: str, title: str, summary: str, traces: list[ToolTrace]) -> Task:
        now = datetime.now(timezone.utc)
        task = Task(
            id=task_id,
            title=title,
            status="completed",
            created_at=now,
            updated_at=now,
            summary=summary,
            tool_traces=traces,
        )
        self._tasks[task_id] = task
        while len(self._tasks) > 50:
            self._tasks.popitem(last=False)
        return task

    def list(self) -> list[Task]:
        return list(reversed(self._tasks.values()))


task_store = InMemoryTaskStore()


class ConversationStore:
    """Web/API projection over cc-mini's SessionStore.

    JSONL session files are the only active conversation source. The legacy
    CittaMind JSON file is imported once and then left untouched as a backup.
    """

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._scope = "CittaMind"
        self._modules = load_cc_mini(settings)
        self._lock = RLock()
        self._session_locks: dict[str, RLock] = {}
        self._store_type = self._build_store_type()
        self._configure_root()
        self._migrate_legacy_conversations()

    def _configure_root(self) -> None:
        self.settings.data_dir.mkdir(parents=True, exist_ok=True)
        self._modules.session._SESSIONS_ROOT = self.settings.data_dir / "sessions"

    def _build_store_type(self):
        base_store = self._modules.session.SessionStore

        class ProductSessionStore(base_store):
            def __init__(self, *args: Any, assistant_metadata: dict[str, Any] | None = None, **kwargs: Any) -> None:
                super().__init__(*args, **kwargs)
                self._assistant_metadata = assistant_metadata

            def append_message(self, message: dict) -> None:
                persisted = deepcopy(message)
                if persisted.get("role") == "assistant" and self._assistant_metadata:
                    if _assistant_message_requests_tool(persisted.get("content", "")):
                        super().append_message(persisted)
                        return
                    persisted["content"] = _add_metadata_block(persisted.get("content", ""), self._assistant_metadata)
                    self._assistant_metadata = None
                super().append_message(persisted)

        return ProductSessionStore

    @contextmanager
    def session_lock(self, session_id: str) -> Iterator[None]:
        with self._lock:
            lock = self._session_locks.setdefault(session_id, RLock())
        with lock:
            yield

    def create(self, title: str = "新对话", project_id: str | None = None) -> Conversation:
        session_id = f"session_{uuid4().hex[:10]}"
        with self.session_lock(session_id):
            store = self._new_store(session_id, project_id)
            normalized = title.strip()
            store._title = "" if normalized in _DEFAULT_TITLES else normalized[:120]
            store._created_at = datetime.now(timezone.utc).isoformat()
            store._save_meta()
        return self.get(session_id) or Conversation(id=session_id, title=title, project_id=project_id)

    def ensure(self, session_id: str, project_id: str | None = None) -> Conversation:
        conversation = self.get(session_id)
        if conversation is not None:
            return conversation
        with self.session_lock(session_id):
            if self.get(session_id) is None:
                store = self._new_store(session_id, project_id)
                store._created_at = datetime.now(timezone.utc).isoformat()
                store._save_meta()
        conversation = self.get(session_id)
        if conversation is None:
            raise RuntimeError("Conversation could not be created.")
        return conversation

    def get(self, session_id: str) -> Conversation | None:
        self._configure_root()
        meta, raw_messages = self._modules.session.SessionStore.load_session(session_id, self._scope)
        if meta is None:
            return None
        messages = self._to_conversation_messages(session_id, raw_messages)
        return Conversation(
            id=meta.session_id,
            title=_public_title(meta.title),
            project_id=_decode_project_id(meta.mode),
            created_at=_parse_datetime(meta.created_at),
            updated_at=_parse_datetime(meta.updated_at),
            messages=messages,
        )

    def list(self) -> list[ConversationSummary]:
        self._configure_root()
        summaries: list[ConversationSummary] = []
        for meta in self._modules.session.SessionStore.list_sessions(self._scope):
            _, raw_messages = self._modules.session.SessionStore.load_session(meta.session_id, self._scope)
            summaries.append(
                ConversationSummary(
                    id=meta.session_id,
                    title=_public_title(meta.title),
                    project_id=_decode_project_id(meta.mode),
                    created_at=_parse_datetime(meta.created_at),
                    updated_at=_parse_datetime(meta.updated_at),
                    message_count=len(self._to_conversation_messages(meta.session_id, raw_messages)),
                )
            )
        return summaries

    def append(self, session_id: str, message: ConversationMessage, project_id: str | None = None) -> Conversation:
        with self.session_lock(session_id):
            self.ensure(session_id, project_id)
            assistant_metadata = _message_metadata(message) if message.role == "agent" else None
            store = self.open_engine_store(session_id, project_id, assistant_metadata=assistant_metadata)
            if message.role == "user":
                content = self.build_user_content(message.content, message.attachments, metadata=_message_metadata(message))
                store.append_message({"role": "user", "content": content})
            else:
                store.append_message({"role": "assistant", "content": message.content})
        conversation = self.get(session_id)
        if conversation is None:
            raise RuntimeError("Conversation could not be loaded after append.")
        return conversation

    def rename(self, session_id: str, title: str) -> Conversation | None:
        with self.session_lock(session_id):
            meta, _ = self._modules.session.SessionStore.load_session(session_id, self._scope)
            if meta is None:
                return None
            store = self.open_engine_store(session_id, _decode_project_id(meta.mode))
            store._title = title.strip()[:120]
            store._save_meta()
        return self.get(session_id)

    def delete(self, session_id: str) -> bool:
        with self.session_lock(session_id):
            meta, _ = self._modules.session.SessionStore.load_session(session_id, self._scope)
            if meta is None:
                return False
            store = self.open_engine_store(session_id, _decode_project_id(meta.mode))
            store._jsonl_path.unlink(missing_ok=True)
            store._meta_path.unlink(missing_ok=True)
        with self._lock:
            self._session_locks.pop(session_id, None)
        return True

    def load_engine_messages(self, session_id: str) -> list[dict]:
        self._configure_root()
        return self._modules.session.SessionStore.load_messages(session_id, self._scope)

    def checkpoint(self, session_id: str) -> "SessionCheckpoint":
        store = self.open_engine_store(session_id)
        return SessionCheckpoint(
            jsonl=store._jsonl_path.read_bytes() if store._jsonl_path.exists() else None,
            meta=store._meta_path.read_bytes() if store._meta_path.exists() else None,
        )

    def restore_checkpoint(self, session_id: str, checkpoint: "SessionCheckpoint") -> None:
        store = self.open_engine_store(session_id)
        _restore_file(store._jsonl_path, checkpoint.jsonl)
        _restore_file(store._meta_path, checkpoint.meta)

    def update_last_agent_metadata(
        self,
        session_id: str,
        project_id: str | None,
        metadata: dict[str, Any],
    ) -> None:
        with self.session_lock(session_id):
            store = self.open_engine_store(session_id, project_id)
            if not store._jsonl_path.exists():
                return
            lines = store._jsonl_path.read_text(encoding="utf-8").splitlines()
            for index in range(len(lines) - 1, -1, -1):
                try:
                    message = json.loads(lines[index])
                except json.JSONDecodeError:
                    continue
                if message.get("role") != "assistant":
                    continue
                if _assistant_message_requests_tool(message.get("content", "")):
                    continue
                message["content"] = _add_metadata_block(message.get("content", ""), metadata)
                lines[index] = json.dumps(message, ensure_ascii=False)
                store._jsonl_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
                return

    def open_engine_store(
        self,
        session_id: str,
        project_id: str | None = None,
        *,
        assistant_metadata: dict[str, Any] | None = None,
    ):
        self._configure_root()
        meta, messages = self._modules.session.SessionStore.load_session(session_id, self._scope)
        store = self._store_type(
            cwd=self._scope,
            model=self.settings.engine_default_model,
            session_id=session_id,
            mode=meta.mode if meta is not None else _encode_project_id(project_id),
            assistant_metadata=assistant_metadata,
        )
        if meta is not None:
            store._message_count = len(messages)
            store._title = "" if meta.title == "(untitled)" else meta.title
            store._created_at = meta.created_at
        return store

    def build_user_content(
        self,
        text: str,
        attachments: list[Attachment],
        *,
        metadata: dict[str, Any],
    ) -> list[dict[str, Any]]:
        labels = [item.name for item in attachments if not item.mime_type.startswith("image/")]
        visible_text = text
        if labels:
            visible_text += "\n\nAttached files: " + ", ".join(labels)
        blocks: list[dict[str, Any]] = [{"type": "text", "text": visible_text}]
        for attachment in attachments:
            image = self._image_block(attachment)
            if image is not None:
                blocks.append(image)
        blocks.append({"type": _WEB_META_BLOCK, **metadata})
        return blocks

    def _image_block(self, attachment: Attachment) -> dict[str, Any] | None:
        if not attachment.mime_type.startswith("image/"):
            return None
        suffix = Path(attachment.name).suffix[:12].lower()
        path = self.settings.data_dir / "uploads" / f"{attachment.id}{suffix}"
        if not path.exists():
            return None
        return {
            "type": "image",
            "source": {
                "type": "base64",
                "media_type": attachment.mime_type,
                "data": base64.b64encode(path.read_bytes()).decode("ascii"),
            },
        }

    def _new_store(self, session_id: str, project_id: str | None):
        self._configure_root()
        return self._store_type(
            cwd=self._scope,
            model=self.settings.engine_default_model,
            session_id=session_id,
            mode=_encode_project_id(project_id),
        )

    def _to_conversation_messages(self, session_id: str, raw_messages: list[dict]) -> list[ConversationMessage]:
        timestamps = self._raw_timestamps(session_id)
        output: list[ConversationMessage] = []
        for index, raw in enumerate(raw_messages):
            role = raw.get("role")
            if role not in {"user", "assistant"}:
                continue
            content = raw.get("content", "")
            metadata = _extract_metadata(content)
            text = sanitize_public_text(_extract_text(content)).strip()
            if metadata:
                text = remove_artifact_links(text, [
                    str(item.get("url") or "") for item in metadata.get("artifacts", []) if isinstance(item, dict)
                ]).strip()
            if text == LEGACY_PLACEHOLDER:
                continue
            if not text and metadata is None:
                continue
            timestamp = timestamps[index] if index < len(timestamps) else None
            created_at = _parse_datetime((metadata or {}).get("created_at") or timestamp)
            message_id = (metadata or {}).get("message_id") or _stable_message_id(session_id, index, created_at)
            output.append(
                ConversationMessage(
                    id=message_id,
                    role="agent" if role == "assistant" else "user",
                    content=text,
                    created_at=created_at,
                    attachments=[Attachment.model_validate(item) for item in (metadata or {}).get("attachments", [])],
                    artifacts=[Artifact.model_validate(item) for item in (metadata or {}).get("artifacts", [])],
                    task_id=(metadata or {}).get("task_id"),
                )
            )
        return output

    def _raw_timestamps(self, session_id: str) -> list[str | None]:
        store = self.open_engine_store(session_id)
        if not store._jsonl_path.exists():
            return []
        timestamps: list[str | None] = []
        for line in store._jsonl_path.read_text(encoding="utf-8").splitlines():
            try:
                timestamps.append(json.loads(line).get("_ts"))
            except json.JSONDecodeError:
                continue
        return timestamps

    def _migrate_legacy_conversations(self) -> None:
        legacy_path = self.settings.data_dir / "conversations.json"
        marker = self.settings.data_dir / ".conversations-json-migrated-v1"
        if marker.exists() or not legacy_path.exists():
            return
        try:
            conversations = [Conversation.model_validate(item) for item in json.loads(legacy_path.read_text(encoding="utf-8"))]
            for conversation in conversations:
                if self.get(conversation.id) is not None:
                    continue
                store = self._new_store(conversation.id, conversation.project_id)
                store._title = "" if conversation.title in _DEFAULT_TITLES else conversation.title
                store._created_at = conversation.created_at.isoformat()
                for message in conversation.messages:
                    if message.content.strip() == LEGACY_PLACEHOLDER:
                        continue
                    metadata = _message_metadata(message)
                    if message.role == "user":
                        content = self.build_user_content(message.content, message.attachments, metadata=metadata)
                        store.append_message({"role": "user", "content": content})
                    else:
                        store._assistant_metadata = metadata
                        store.append_message({"role": "assistant", "content": message.content})
                self._restore_meta_dates(store, conversation.created_at, conversation.updated_at)
            marker.write_text(datetime.now(timezone.utc).isoformat(), encoding="utf-8")
        except (OSError, TypeError, ValueError):
            return

    @staticmethod
    def _restore_meta_dates(store: Any, created_at: datetime, updated_at: datetime) -> None:
        if not store._meta_path.exists():
            store._save_meta()
        payload = json.loads(store._meta_path.read_text(encoding="utf-8"))
        payload["created_at"] = created_at.isoformat()
        payload["updated_at"] = updated_at.isoformat()
        store._meta_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")


def _message_metadata(message: ConversationMessage) -> dict[str, Any]:
    return {
        "message_id": message.id,
        "created_at": message.created_at.isoformat(),
        "attachments": [item.model_dump(mode="json") for item in message.attachments],
        "artifacts": [item.model_dump(mode="json") for item in message.artifacts],
        "task_id": message.task_id,
    }


@dataclass(frozen=True)
class SessionCheckpoint:
    jsonl: bytes | None
    meta: bytes | None


def _add_metadata_block(content: Any, metadata: dict[str, Any]) -> list[dict[str, Any]]:
    if isinstance(content, str):
        blocks = [{"type": "text", "text": content}]
    elif isinstance(content, list):
        blocks = [
            block for block in content
            if not (isinstance(block, dict) and block.get("type") == _WEB_META_BLOCK)
        ]
    else:
        blocks = [{"type": "text", "text": str(content)}]
    blocks.append({"type": _WEB_META_BLOCK, **metadata})
    return blocks


def _extract_metadata(content: Any) -> dict[str, Any] | None:
    if not isinstance(content, list):
        return None
    for block in reversed(content):
        if isinstance(block, dict) and block.get("type") == _WEB_META_BLOCK:
            return block
    return None


def _extract_text(content: Any) -> str:
    if isinstance(content, str):
        return content
    if not isinstance(content, list):
        return str(content or "")
    return "".join(
        str(block.get("text", ""))
        for block in content
        if isinstance(block, dict) and block.get("type") == "text"
    )


def _assistant_message_requests_tool(content: Any) -> bool:
    if not isinstance(content, list):
        return False
    return any(
        isinstance(block, dict) and block.get("type") == "tool_use"
        for block in content
    )


def _stable_message_id(session_id: str, index: int, created_at: datetime) -> str:
    digest = hashlib.sha1(f"{session_id}:{index}:{created_at.isoformat()}".encode()).hexdigest()[:10]
    return f"message_{digest}"


def _parse_datetime(value: str | datetime | None) -> datetime:
    if isinstance(value, datetime):
        parsed = value
    elif value:
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            parsed = datetime.now(timezone.utc)
    else:
        parsed = datetime.now(timezone.utc)
    return parsed if parsed.tzinfo is not None else parsed.replace(tzinfo=timezone.utc)


def _public_title(title: str) -> str:
    return "新对话" if title in _DEFAULT_TITLES else sanitize_public_text(title)


def _encode_project_id(project_id: str | None) -> str:
    if not project_id:
        return "cittamind"
    encoded = base64.urlsafe_b64encode(project_id.encode()).decode().rstrip("=")
    return f"cittamind:{encoded}"


def _decode_project_id(mode: str | None) -> str | None:
    if not mode or not mode.startswith("cittamind:"):
        return None
    encoded = mode.split(":", 1)[1]
    try:
        return base64.urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4)).decode()
    except (ValueError, UnicodeDecodeError):
        return None


def _restore_file(path: Path, content: bytes | None) -> None:
    if content is None:
        path.unlink(missing_ok=True)
    else:
        path.write_bytes(content)


@lru_cache(maxsize=1)
def get_conversation_store() -> ConversationStore:
    return ConversationStore(get_settings())
