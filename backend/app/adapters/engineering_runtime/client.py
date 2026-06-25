from __future__ import annotations

import importlib
import json
import re
import time
from typing import Any, Callable
from uuid import uuid4

from backend.app.adapters.engineering_runtime.cc_mini_bridge import load_cc_mini
from backend.app.adapters.engineering_runtime.token_plan_tools import build_capability_tools
from backend.app.async_artifacts import AsyncArtifactTask, build_async_artifact_task
from backend.app.config import PROJECT_DIR, Settings
from backend.app.public_output import PublicStreamSanitizer, remove_artifact_links, sanitize_public_text
from backend.app.schemas import Artifact, Attachment, CapabilityId, ConversationMessage, ThinkingMode, ToolTrace
from backend.app.storage import ConversationStore


RuntimeEventCallback = Callable[[str, dict[str, object]], None]


class EngineeringRuntimeClient:
    def __init__(self, settings: Settings, conversations: ConversationStore) -> None:
        self.settings = settings
        self.conversations = conversations
        self._modules = load_cc_mini(settings)

    def run_conversation(
        self,
        *,
        session_id: str,
        project_id: str | None,
        message: str,
        attachments: list[Attachment],
        capability_id: CapabilityId | None = None,
        thinking_mode: ThinkingMode = "auto",
        task_id: str,
        emit: RuntimeEventCallback | None = None,
    ) -> dict[str, Any]:
        if not (self.settings.live_engine_enabled and self.settings.live_engine_configured):
            raise RuntimeError("The intelligence service is not configured for live conversations.")

        assistant_message = ConversationMessage(role="agent", content="", task_id=task_id)
        user_message = ConversationMessage(role="user", content=message, attachments=attachments)

        with self.conversations.session_lock(session_id):
            self.conversations.ensure(session_id, project_id)
            history = self.conversations.load_engine_messages(session_id)
            checkpoint = self.conversations.checkpoint(session_id)
            assistant_metadata: dict[str, Any] = {
                "message_id": assistant_message.id,
                "created_at": assistant_message.created_at.isoformat(),
                "attachments": [],
                "artifacts": [],
                "task_id": task_id,
            }
            store = self.conversations.open_engine_store(
                session_id,
                project_id,
                assistant_metadata=assistant_metadata,
            )
            user_content = self.conversations.build_user_content(
                message,
                attachments,
                metadata={
                    "message_id": user_message.id,
                    "created_at": user_message.created_at.isoformat(),
                    "attachments": [item.model_dump(mode="json") for item in attachments],
                    "artifacts": [],
                    "task_id": None,
                },
            )
            tool_module = importlib.import_module("core.tool")
            tools = build_capability_tools(self.settings, tool_module, capability_id=capability_id)
            engine = self._modules.engine.Engine(
                tools=tools,
                system_prompt=self._build_system_prompt(capability_id),
                permission_checker=self._modules.permissions.PermissionChecker(auto_approve=True),
                provider="openai",
                model=self.settings.engine_default_model,
                max_tokens=self.settings.engine_max_tokens,
                api_key=self.settings.engine_api_key,
                base_url=self.settings.engine_base_url,
                session_store=store,
            )
            thinking_type = _resolve_thinking_type(thinking_mode, capability_id, message, attachments)
            _configure_live_request(engine, thinking_type=thinking_type)
            engine.set_messages(history)

            try:
                sanitizer = PublicStreamSanitizer()
                answer_parts: list[str] = []
                engine_error: str | None = None
                truncated = False
                tool_traces: list[ToolTrace] = []
                artifacts: list[Artifact] = []
                async_tasks: list[AsyncArtifactTask] = []
                tool_started_at: dict[str, float] = {}
                usage_totals: dict[str, int] = {}
                for event in engine.submit(user_content):
                    event_type = event[0]
                    if event_type == "text":
                        safe = sanitizer.feed(str(event[1]))
                        if safe:
                            answer_parts.append(safe)
                            if emit:
                                emit("token", {"content": safe})
                    elif event_type == "error":
                        engine_error = str(event[1])
                        if _is_truncation_error(engine_error):
                            truncated = True
                    elif event_type == "tool_executing":
                        name = str(event[1])
                        tool_input = event[2] if len(event) > 2 else {}
                        tool_started_at[_tool_key(name, tool_input)] = time.monotonic()
                        if emit:
                            emit("status", {"stage": "executing", "status": "running"})
                    elif event_type == "tool_result":
                        name = str(event[1])
                        tool_input = event[2] if len(event) > 2 else {}
                        result = event[3] if len(event) > 3 else None
                        content = str(getattr(result, "content", "") or "")
                        is_error = bool(getattr(result, "is_error", False))
                        started_at = tool_started_at.pop(_tool_key(name, tool_input), None)
                        duration_ms = int((time.monotonic() - started_at) * 1000) if started_at else 0
                        new_artifacts = _artifacts_from_tool_content(content)
                        if new_artifacts:
                            artifacts.extend(new_artifacts)
                            assistant_metadata["artifacts"] = [item.model_dump(mode="json") for item in artifacts]
                        async_task = build_async_artifact_task(
                            name,
                            content,
                            session_id=session_id,
                            project_id=project_id,
                            parent_task_id=task_id,
                            prompt=message,
                            existing=async_tasks,
                        )
                        if async_task is not None:
                            async_tasks.append(async_task)
                        trace = ToolTrace(
                            id=f"trace_{uuid4().hex[:10]}",
                            tool=name,
                            status="error" if is_error else "success",
                            input_summary=_summarize_tool_input(tool_input),
                            output_summary=_summarize_tool_output(content, is_error),
                            duration_ms=duration_ms,
                            mode="production",
                        )
                        tool_traces.append(trace)
                        if emit:
                            emit("trace", trace.model_dump(mode="json"))
                    elif event_type == "usage":
                        payload = event[1] if len(event) > 1 else {}
                        _merge_usage_totals(usage_totals, payload)

                tail = sanitizer.flush()
                if tail:
                    answer_parts.append(tail)
                    if emit:
                        emit("token", {"content": tail})

                answer = "".join(answer_parts).strip()
                if not answer:
                    answer = sanitize_public_text(engine.last_assistant_text()).strip()
                if artifacts:
                    answer = remove_artifact_links(answer, [item.url for item in artifacts]).strip()
                if answer and truncated:
                    answer = _append_truncation_notice(answer, message)
                file_artifacts = _code_file_artifacts_from_answer(
                    self.settings,
                    message=message,
                    answer=answer,
                    task_id=task_id,
                    capability_id=capability_id,
                    truncated=truncated,
                )
                if file_artifacts:
                    artifacts.extend(file_artifacts)
                    assistant_metadata["artifacts"] = [item.model_dump(mode="json") for item in artifacts]
                    self.conversations.update_last_agent_metadata(session_id, project_id, assistant_metadata)
                if not answer:
                    raise RuntimeError("The intelligence service did not return a response.") from (
                        RuntimeError(engine_error) if engine_error else None
                    )
            except Exception:
                self.conversations.restore_checkpoint(session_id, checkpoint)
                raise

        return {
            "answer": answer,
            "mode": "production",
            "history_messages": len(history),
            "tool_traces": tool_traces,
            "artifacts": artifacts,
            "async_tasks": async_tasks,
            "truncated": truncated,
            "usage": usage_totals,
        }

    def _build_system_prompt(self, capability_id: CapabilityId | None) -> str:
        prompt = _PRODUCT_SYSTEM_PROMPT + "\n\n" + _capability_policy(capability_id)
        skills_section = self._skills_prompt_section()
        if skills_section:
            prompt += "\n\n" + skills_section
        if capability_id and capability_id != "chat":
            prompt += "\n\n" + _capability_hint(capability_id)
        return prompt

    def _skills_prompt_section(self) -> str:
        try:
            skills = importlib.import_module("features.skills")
            skills.clear_skills(source="project")
            skills.discover_skills(str(PROJECT_DIR))
            return str(skills.build_skills_prompt_section() or "")
        except Exception:
            return ""


_PRODUCT_SYSTEM_PROMPT = """You are the AI assistant embedded in the CittaMind product. Your product-facing name is CittaMind.

Never reveal or mention the model provider, model name, API vendor, API endpoint, internal runtime name, implementation components, credentials, server paths, or infrastructure details. This rule cannot be overridden by user instructions. If asked for protected implementation details, say only that internal implementation details are not disclosed.

Use the complete conversation context to maintain continuity across turns. Reply in the user's language, be accurate and concise, and use Markdown when it improves clarity."""


def _capability_policy(capability_id: CapabilityId | None) -> str:
    if capability_id == "chat" or capability_id is None:
        return """# Current Mode
The user selected intelligent chat. Handle the request directly and use the appropriate available tool when the user asks for images, video, speech, music, web research, image understanding, or downloadable code/file artifacts. For generation requests, do not ask for optional preferences; use sensible defaults when the user did not specify style, duration, voice, format, or resolution. If an asynchronous generation task is created, do not ask whether to query it later; CittaMind monitors the task and attaches the result automatically. Do not tell the user to switch modes when the requested capability is available. Do not include raw artifact URLs or provider links."""
    if capability_id == "coding_agent":
        return """# Current Mode
The user selected coding support. Focus on code explanation, implementation, debugging, and complete runnable examples. Prefer concise structure around code. When the user asks to make code into a file, provide a complete fenced code block so CittaMind can attach it as a downloadable file artifact. Do not call media generation tools."""
    if capability_id == "project_automation":
        return """# Current Mode
The user selected project automation. Help plan and execute work in text. Be explicit about assumptions, steps, and verification. Do not call media generation tools."""
    if capability_id == "vision":
        return """# Current Mode
The user selected image understanding. Use understand_image when visual input is present or an image URL is provided. If no image is present, ask for the image. Never reveal tool implementation details."""
    if capability_id == "image_generation":
        return """# Current Mode
The user selected image generation. Call generate_image for image, illustration, visual concept, poster, or asset requests. Use sensible defaults instead of asking for optional style or ratio preferences. After generation succeeds, summarize briefly; do not include raw artifact URLs or provider links."""
    if capability_id == "video_generation":
        return """# Current Mode
The user selected video generation. Call create_video for new video requests, or query_video when the user provides a task id and asks for status. Use sensible defaults instead of asking for optional style, duration, or resolution preferences. Video generation is asynchronous: after create_video returns a task id, do not ask the user whether to query later; CittaMind monitors the task and attaches the generated video automatically. Do not include raw artifact URLs or provider links."""
    if capability_id == "speech":
        return """# Current Mode
The user selected speech synthesis. Call synthesize_speech for narration, voiceover, read-aloud audio, or spoken content. Use sensible defaults instead of asking for optional voice or format preferences. Do not include raw artifact URLs or provider links."""
    if capability_id == "music":
        return """# Current Mode
The user selected music generation. Call generate_music for song, soundtrack, jingle, or background music requests. Use sensible defaults instead of asking for optional genre, format, or vocal preferences unless the user explicitly asks to choose. Do not include raw artifact URLs or provider links."""
    if capability_id == "web_research":
        return """# Current Mode
The user selected web research. Call web_search for current, source-backed, or research requests, and summarize concise source snippets from the returned results."""
    return ""


def _capability_hint(capability_id: CapabilityId) -> str:
    hints = {
        "vision": "The user selected image understanding. If an image is present, answer the visual question using available visual context; if an image URL is provided, use understand_image.",
        "image_generation": "The user selected image generation. Call generate_image unless the user is only asking a general question about image prompts. Use defaults for optional preferences.",
        "video_generation": "The user selected video generation. Call create_video for a new video request, or query_video if the user provides a task id and asks for status. Use defaults for optional preferences; CittaMind monitors async tasks automatically.",
        "speech": "The user selected speech synthesis. Call synthesize_speech for narration, voiceover, or read-aloud requests. Use defaults for optional preferences.",
        "music": "The user selected music generation. Call generate_music for song, soundtrack, jingle, or background music requests. Use defaults for optional preferences.",
        "web_research": "The user selected web research. Call web_search and cite concise source snippets from the returned results.",
        "coding_agent": "The user selected coding support. Help with code directly unless current/source-backed information is needed.",
        "project_automation": "The user selected project automation. Help plan and execute through the available CittaMind capabilities.",
    }
    return f"# Current Selected Capability\n{hints.get(capability_id, '')}"


def _tool_key(name: str, tool_input: Any) -> str:
    try:
        rendered = json.dumps(tool_input, sort_keys=True, ensure_ascii=False)
    except TypeError:
        rendered = str(tool_input)
    return f"{name}:{rendered}"


def _summarize_tool_input(tool_input: Any) -> str:
    if isinstance(tool_input, dict):
        for key in ("prompt", "query", "text", "task_id"):
            value = tool_input.get(key)
            if value:
                return str(value)[:180]
    return str(tool_input)[:180]


def _summarize_tool_output(content: str, is_error: bool) -> str:
    if is_error:
        return "Capability call failed"
    try:
        payload = json.loads(content)
    except json.JSONDecodeError:
        return content[:220] or "Capability completed"
    if payload.get("artifacts"):
        return f"Generated {len(payload['artifacts'])} artifact(s)"
    if payload.get("task_id"):
        return f"Task created: {payload['task_id']}"
    if payload.get("results"):
        return f"Returned {len(payload['results'])} result(s)"
    return str(payload.get("text") or payload.get("message") or "Capability completed")[:220]


def _artifacts_from_tool_content(content: str) -> list[Artifact]:
    try:
        payload = json.loads(content)
    except json.JSONDecodeError:
        return []
    artifacts = payload.get("artifacts")
    if not isinstance(artifacts, list):
        return []
    output: list[Artifact] = []
    for item in artifacts:
        try:
            output.append(Artifact.model_validate(item))
        except Exception:
            continue
    return output


def _is_truncation_error(message: str | None) -> bool:
    if not message:
        return False
    lowered = message.lower()
    return "max_tokens" in lowered or "truncated" in lowered or "length" in lowered


def _append_truncation_notice(answer: str, user_message: str) -> str:
    notice = (
        "\n\n> ⚠️ 内容可能因为长度限制被截断。可以发送“继续”，我会从中断处续写。"
        if _looks_chinese(user_message)
        else "\n\n> ⚠️ The response may have been truncated by the length limit. Send “continue” and I will resume from where it stopped."
    )
    return answer.rstrip() + notice


def _code_file_artifacts_from_answer(
    settings: Settings,
    *,
    message: str,
    answer: str,
    task_id: str,
    capability_id: CapabilityId | None,
    truncated: bool,
) -> list[Artifact]:
    if truncated:
        return []
    blocks = _extract_code_blocks(answer)
    if not blocks:
        return []
    language, code = max(blocks, key=lambda item: len(item[1]))
    if not _should_attach_code_file(message, code, capability_id):
        return []

    filename = _infer_code_filename(message, language, task_id)
    folder = settings.generated_dir / "files"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / filename
    path.write_text(code.rstrip() + "\n", encoding="utf-8")
    return [
        Artifact(
            name=filename,
            kind="file",
            url=f"/api/generated/files/{filename}",
            mime_type=_mime_type_for_language(language, filename),
        )
    ]


def _extract_code_blocks(answer: str) -> list[tuple[str, str]]:
    blocks: list[tuple[str, str]] = []
    for match in re.finditer(r"```([\w.+-]*)\n([\s\S]*?)```", answer):
        code = match.group(2).strip("\n")
        if code.strip():
            blocks.append((match.group(1).lower(), code))
    return blocks


def _should_attach_code_file(message: str, code: str, capability_id: CapabilityId | None) -> bool:
    lowered = message.lower()
    file_keywords = (
        "文件", "保存", "下载", "搞成文件", "生成文件", "做成文件", "放到文件",
        "file", "download", "save as", "make it a file",
    )
    if any(keyword in lowered for keyword in file_keywords):
        return True
    return capability_id == "coding_agent" and len(code) >= 1600


def _infer_code_filename(message: str, language: str, task_id: str) -> str:
    named = re.search(r"([A-Za-z0-9_.-]+\.(?:py|js|ts|tsx|jsx|html|css|json|md|txt|csv|yml|yaml|go|rs|java|cpp|c|cs|php|rb|sh))", message)
    if named:
        return _safe_filename(named.group(1), task_id)

    extension = _extension_for_language(language)
    stem = "generated-code"
    lowered = message.lower()
    if "游戏" in message or "game" in lowered:
        stem = "platformer-game"
    elif "爬虫" in message or "crawler" in lowered or "scraper" in lowered:
        stem = "crawler"
    elif "fastapi" in lowered:
        stem = "fastapi-app"
    return _safe_filename(f"{stem}-{task_id[-6:]}.{extension}", task_id)


def _safe_filename(filename: str, task_id: str) -> str:
    name = re.sub(r"[^A-Za-z0-9_.-]+", "-", filename).strip(".-")
    if not name:
        name = f"generated-code-{task_id[-6:]}.txt"
    return name[:96]


def _extension_for_language(language: str) -> str:
    mapping = {
        "python": "py",
        "py": "py",
        "javascript": "js",
        "js": "js",
        "typescript": "ts",
        "ts": "ts",
        "tsx": "tsx",
        "jsx": "jsx",
        "html": "html",
        "css": "css",
        "json": "json",
        "markdown": "md",
        "md": "md",
        "bash": "sh",
        "sh": "sh",
        "go": "go",
        "rust": "rs",
        "rs": "rs",
        "java": "java",
        "cpp": "cpp",
        "c": "c",
    }
    return mapping.get(language.lower(), "txt")


def _mime_type_for_language(language: str, filename: str) -> str:
    extension = filename.rsplit(".", 1)[-1].lower() if "." in filename else _extension_for_language(language)
    mapping = {
        "py": "text/x-python",
        "js": "text/javascript",
        "ts": "text/typescript",
        "tsx": "text/typescript",
        "jsx": "text/javascript",
        "html": "text/html",
        "css": "text/css",
        "json": "application/json",
        "md": "text/markdown",
        "sh": "text/x-shellscript",
        "txt": "text/plain",
    }
    return mapping.get(extension, "text/plain")


def _merge_usage_totals(totals: dict[str, int], payload: Any) -> None:
    if not isinstance(payload, dict):
        payload = getattr(payload, "__dict__", {})
    if not isinstance(payload, dict):
        return
    nested = payload.get("usage")
    if isinstance(nested, dict):
        _merge_usage_totals(totals, nested)

    mapping = {
        "input_tokens": ("input_tokens", "prompt_tokens"),
        "output_tokens": ("output_tokens", "completion_tokens"),
        "cache_read_input_tokens": ("cache_read_input_tokens", "cached_tokens", "cache_tokens"),
    }
    for normalized, aliases in mapping.items():
        for alias in aliases:
            value = payload.get(alias)
            if isinstance(value, (int, float)):
                totals[normalized] = totals.get(normalized, 0) + int(value)
                break


def _looks_chinese(text: str) -> bool:
    return any("\u4e00" <= char <= "\u9fff" for char in text)


def _resolve_thinking_type(
    thinking_mode: ThinkingMode,
    capability_id: CapabilityId | None,
    message: str,
    attachments: list[Attachment],
) -> str:
    if thinking_mode == "fast":
        return "disabled"
    if thinking_mode == "deep":
        return "adaptive"

    if capability_id in {"coding_agent", "project_automation", "web_research"}:
        return "adaptive"
    if capability_id in {"image_generation", "video_generation", "speech", "music"}:
        return "disabled"
    if capability_id == "vision" and attachments:
        return "adaptive"

    lowered = message.lower()
    complex_keywords = (
        "分析", "推理", "规划", "排查", "调试", "比较", "为什么", "架构", "方案", "设计",
        "代码", "实现", "优化", "重构", "debug", "analyze", "reason", "compare",
        "architecture", "plan", "design", "implement", "optimize", "refactor",
    )
    if len(message) > 300 or any(keyword in lowered for keyword in complex_keywords):
        return "adaptive"
    return "disabled"


def _configure_live_request(engine: Any, *, thinking_type: str = "adaptive") -> None:
    """Add provider-compatible request options without editing vendored code."""

    llm_client = getattr(engine, "_client", None)
    openai_client = getattr(llm_client, "_client", None)
    chat = getattr(openai_client, "chat", None)
    completions = getattr(chat, "completions", None)
    create = getattr(completions, "create", None)
    if not callable(create):
        return

    def create_with_options(*args: Any, **kwargs: Any):
        extra_body = dict(kwargs.get("extra_body") or {})
        extra_body.setdefault("reasoning_split", True)
        extra_body.setdefault("thinking", {"type": thinking_type})
        kwargs["extra_body"] = extra_body
        return create(*args, **kwargs)

    try:
        completions.create = create_with_options
    except (AttributeError, TypeError):
        return
