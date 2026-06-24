from __future__ import annotations

import asyncio
import json
from queue import Queue
from threading import Thread
from typing import Any

from backend.app.adapters.capability_engine.client import CapabilityEngineClient
from backend.app.config import Settings
from backend.app.schemas import CapabilityId


def build_capability_tools(
    settings: Settings,
    tool_module: Any,
    capability_id: CapabilityId | None = None,
) -> list[Any]:
    Tool = tool_module.Tool
    ToolResult = tool_module.ToolResult

    class _BaseCapabilityTool(Tool):
        client = CapabilityEngineClient(settings)

        def _ok(self, result: dict[str, Any]) -> Any:
            return ToolResult(content=json.dumps(_public_tool_payload(result), ensure_ascii=False))

        def _error(self) -> Any:
            return ToolResult(
                content=json.dumps(
                    {
                        "ok": False,
                        "message": "The requested capability is temporarily unavailable. Please try again later.",
                    },
                    ensure_ascii=False,
                ),
                is_error=True,
            )

        def is_read_only(self) -> bool:
            return False

    class WebSearchTool(_BaseCapabilityTool):
        @property
        def name(self) -> str:
            return "web_search"

        @property
        def description(self) -> str:
            return "Search the web for current information and return concise source snippets. Use this when the user asks for recent, current, or source-backed information."

        @property
        def input_schema(self) -> dict[str, Any]:
            return {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "The search query."},
                },
                "required": ["query"],
                "additionalProperties": False,
            }

        def execute(self, query: str) -> Any:
            try:
                return self._ok(_run_async(self.client.web_search(query, use_live_engine=True)))
            except Exception:
                return self._error()

        def get_activity_description(self, query: str) -> str:
            return f"Searching: {query[:80]}"

        def is_read_only(self) -> bool:
            return True

    class UnderstandImageTool(_BaseCapabilityTool):
        @property
        def name(self) -> str:
            return "understand_image"

        @property
        def description(self) -> str:
            return "Analyze an image from an HTTP/HTTPS URL or local uploaded file path. Use this for visual questions, OCR, image comparison, or describing an image."

        @property
        def input_schema(self) -> dict[str, Any]:
            return {
                "type": "object",
                "properties": {
                    "prompt": {"type": "string", "description": "The question or analysis instruction."},
                    "image_url": {"type": "string", "description": "HTTP/HTTPS URL or local file path for the image."},
                },
                "required": ["prompt", "image_url"],
                "additionalProperties": False,
            }

        def execute(self, prompt: str, image_url: str) -> Any:
            try:
                return self._ok(_run_async(self.client.understand_image(prompt=prompt, image_url=image_url, use_live_engine=True)))
            except Exception:
                return self._error()

        def get_activity_description(self, prompt: str, image_url: str) -> str:
            return f"Analyzing image: {prompt[:80]}"

        def is_read_only(self) -> bool:
            return True

    class GenerateImageTool(_BaseCapabilityTool):
        @property
        def name(self) -> str:
            return "generate_image"

        @property
        def description(self) -> str:
            return "Generate one or more images from a text prompt. Use this when the user asks for a picture, illustration, visual concept, poster, product image, or image asset."

        @property
        def input_schema(self) -> dict[str, Any]:
            return {
                "type": "object",
                "properties": {
                    "prompt": {"type": "string", "description": "Detailed image prompt."},
                    "aspect_ratio": {
                        "type": "string",
                        "enum": ["1:1", "16:9", "4:3", "3:2", "2:3", "3:4", "9:16", "21:9"],
                        "default": "1:1",
                    },
                    "n": {"type": "integer", "minimum": 1, "maximum": 4, "default": 1},
                },
                "required": ["prompt"],
                "additionalProperties": False,
            }

        def execute(self, prompt: str, aspect_ratio: str = "1:1", n: int = 1) -> Any:
            try:
                return self._ok(_run_async(self.client.image_generation(prompt, aspect_ratio=aspect_ratio, n=n, use_live_engine=True)))
            except Exception:
                return self._error()

        def get_activity_description(self, prompt: str, aspect_ratio: str = "1:1", n: int = 1) -> str:
            return f"Generating image: {prompt[:80]}"

    class CreateVideoTool(_BaseCapabilityTool):
        @property
        def name(self) -> str:
            return "create_video"

        @property
        def description(self) -> str:
            return "Create an asynchronous text-to-video generation task. Return the task id, then use query_video later to check completion."

        @property
        def input_schema(self) -> dict[str, Any]:
            return {
                "type": "object",
                "properties": {
                    "prompt": {"type": "string", "description": "Detailed video prompt. Camera movement instructions may be included in brackets."},
                    "duration": {"type": "integer", "enum": [6, 10], "default": 6},
                    "resolution": {"type": "string", "enum": ["720P", "768P", "1080P"], "default": "768P"},
                },
                "required": ["prompt"],
                "additionalProperties": False,
            }

        def execute(self, prompt: str, duration: int = 6, resolution: str = "768P") -> Any:
            try:
                return self._ok(_run_async(self.client.video_generation(prompt, duration=duration, resolution=resolution, use_live_engine=True)))
            except Exception:
                return self._error()

        def get_activity_description(self, prompt: str, duration: int = 6, resolution: str = "768P") -> str:
            return f"Creating video task: {prompt[:80]}"

    class QueryVideoTool(_BaseCapabilityTool):
        @property
        def name(self) -> str:
            return "query_video"

        @property
        def description(self) -> str:
            return "Check a video generation task by task id and return status plus a generated video artifact when complete."

        @property
        def input_schema(self) -> dict[str, Any]:
            return {
                "type": "object",
                "properties": {
                    "task_id": {"type": "string", "description": "The video generation task id."},
                },
                "required": ["task_id"],
                "additionalProperties": False,
            }

        def execute(self, task_id: str) -> Any:
            try:
                return self._ok(_run_async(self.client.query_video(task_id, use_live_engine=True)))
            except Exception:
                return self._error()

        def get_activity_description(self, task_id: str) -> str:
            return f"Checking video task: {task_id}"

        def is_read_only(self) -> bool:
            return True

    class SynthesizeSpeechTool(_BaseCapabilityTool):
        @property
        def name(self) -> str:
            return "synthesize_speech"

        @property
        def description(self) -> str:
            return "Generate speech audio from text. Use this when the user asks for narration, voiceover, read-aloud audio, or spoken content."

        @property
        def input_schema(self) -> dict[str, Any]:
            return {
                "type": "object",
                "properties": {
                    "text": {"type": "string", "description": "Text to speak."},
                    "voice_id": {"type": "string", "default": "male-qn-qingse", "description": "Optional voice id."},
                    "emotion": {"type": "string", "description": "Optional emotion label, such as happy, sad, angry, fearful, disgusted, surprised, or neutral."},
                },
                "required": ["text"],
                "additionalProperties": False,
            }

        def execute(self, text: str, voice_id: str = "male-qn-qingse", emotion: str | None = None) -> Any:
            try:
                return self._ok(_run_async(self.client.speech(text, voice_id=voice_id, emotion=emotion, use_live_engine=True)))
            except Exception:
                return self._error()

        def get_activity_description(self, text: str, voice_id: str = "male-qn-qingse", emotion: str | None = None) -> str:
            return f"Generating speech: {text[:80]}"

    class GenerateMusicTool(_BaseCapabilityTool):
        @property
        def name(self) -> str:
            return "generate_music"

        @property
        def description(self) -> str:
            return "Generate music audio from a music style prompt and optional lyrics. Use this when the user asks for song, background music, jingle, or soundtrack generation."

        @property
        def input_schema(self) -> dict[str, Any]:
            return {
                "type": "object",
                "properties": {
                    "prompt": {"type": "string", "description": "Music style tags or description, e.g. genre, mood, instrumentation, tempo."},
                    "lyrics": {"type": "string", "description": "Optional lyrics with sections like [verse] and [chorus]."},
                    "is_instrumental": {"type": "boolean", "description": "Use true for background music or music without vocals. If lyrics are provided, use false.", "default": True},
                },
                "required": ["prompt"],
                "additionalProperties": False,
            }

        def execute(self, prompt: str, lyrics: str | None = None, is_instrumental: bool | None = None) -> Any:
            try:
                return self._ok(_run_async(self.client.music(prompt, lyrics=lyrics, is_instrumental=is_instrumental, use_live_engine=True)))
            except Exception:
                return self._error()

        def get_activity_description(self, prompt: str, lyrics: str | None = None, is_instrumental: bool | None = None) -> str:
            return f"Generating music: {prompt[:80]}"

    tools_by_name = {
        "web_search": WebSearchTool(),
        "understand_image": UnderstandImageTool(),
        "generate_image": GenerateImageTool(),
        "create_video": CreateVideoTool(),
        "query_video": QueryVideoTool(),
        "synthesize_speech": SynthesizeSpeechTool(),
        "generate_music": GenerateMusicTool(),
    }
    selected = _tool_names_for_capability(capability_id)
    return [tools_by_name[name] for name in selected]


def _tool_names_for_capability(capability_id: CapabilityId | None) -> tuple[str, ...]:
    if capability_id == "chat" or capability_id is None:
        return (
            "web_search",
            "understand_image",
            "generate_image",
            "create_video",
            "query_video",
            "synthesize_speech",
            "generate_music",
        )
    if capability_id == "vision":
        return ("understand_image",)
    if capability_id == "image_generation":
        return ("generate_image",)
    if capability_id == "video_generation":
        return ("create_video", "query_video")
    if capability_id == "speech":
        return ("synthesize_speech",)
    if capability_id == "music":
        return ("generate_music",)
    if capability_id == "web_research":
        return ("web_search",)
    return ()


def _run_async(coro: Any) -> Any:
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)

    queue: Queue[tuple[bool, Any]] = Queue()

    def runner() -> None:
        try:
            queue.put((True, asyncio.run(coro)))
        except BaseException as exc:
            queue.put((False, exc))

    thread = Thread(target=runner, daemon=True)
    thread.start()
    ok, value = queue.get()
    if ok:
        return value
    raise value


def _public_tool_payload(result: dict[str, Any]) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "ok": True,
        "capability": result.get("capability"),
        "mode": result.get("mode"),
    }
    for key in ("text", "task_id", "artifacts", "results"):
        value = result.get(key)
        if value:
            payload[key] = value
    raw = result.get("raw") or {}
    if isinstance(raw, dict):
        for key in ("status", "video_width", "video_height"):
            if raw.get(key) is not None:
                payload[key] = raw[key]
    return payload
