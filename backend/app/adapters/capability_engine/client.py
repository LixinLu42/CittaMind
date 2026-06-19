from __future__ import annotations

from typing import Any

import httpx

from backend.app.config import Settings


class CapabilityEngineClient:
    """Private model engine adapter.

    The adapter defaults to sandbox mode. Live calls require both a local API
    key and an explicit opt-in flag, which prevents accidental token spend.
    """

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    @property
    def can_call_live_engine(self) -> bool:
        return self.settings.live_engine_configured and self.settings.live_engine_enabled and bool(self.settings.engine_base_url)

    async def chat(self, prompt: str, *, use_live_engine: bool = False) -> dict[str, Any]:
        if use_live_engine and self.can_call_live_engine:
            return await self._real_chat(prompt)
        return self._mock("chat", prompt, text="Sandbox chat response ready.")

    async def vision(self, prompt: str, inputs: dict[str, Any] | None = None, *, use_live_engine: bool = False) -> dict[str, Any]:
        inputs = inputs or {}
        if use_live_engine and self.can_call_live_engine and inputs.get("image_url"):
            return await self._real_chat_with_media(prompt, "image_url", inputs["image_url"])
        return self._mock("vision", prompt, observation="Mock vision result with image reasoning placeholder.")

    async def image_generation(self, prompt: str, *, use_live_engine: bool = False) -> dict[str, Any]:
        return self._mock(
            "image_generation",
            prompt,
            asset_url="sandbox://capability/image-generation",
            note="Image generation is wired as a capability boundary and disabled by default.",
        )

    async def video_generation(self, prompt: str, *, use_live_engine: bool = False) -> dict[str, Any]:
        return self._mock(
            "video_generation",
            prompt,
            asset_url="sandbox://capability/video-generation",
            note="Video generation should run through the capability engine after API contract confirmation.",
        )

    async def speech(self, prompt: str, *, use_live_engine: bool = False) -> dict[str, Any]:
        return self._mock(
            "speech",
            prompt,
            asset_url="sandbox://capability/speech",
            note="Speech synthesis is exposed as a capability entry point.",
        )

    async def music(self, prompt: str, *, use_live_engine: bool = False) -> dict[str, Any]:
        return self._mock(
            "music",
            prompt,
            asset_url="sandbox://capability/music",
            note="Music generation is exposed as a capability entry point.",
        )

    async def web_research(self, query: str, *, use_live_engine: bool = False) -> dict[str, Any]:
        return {
            "capability": "web_research",
            "engine": "cittamind_research_engine",
            "mode": "sandbox",
            "query": query,
            "results": [
                {
                    "title": "Local MVP web research placeholder",
                    "url": "sandbox://web-research/local",
                    "snippet": "The runtime keeps web research behind a tool boundary until a live search engine is selected.",
                }
            ],
        }

    async def _real_chat(self, prompt: str) -> dict[str, Any]:
        payload = {
            "model": self.settings.engine_default_model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 256,
        }
        return await self._post_chat_completions(payload, "chat")

    async def _real_chat_with_media(self, prompt: str, media_type: str, url: str) -> dict[str, Any]:
        payload = {
            "model": self.settings.engine_default_model,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {media_type: {"url": url}, "type": media_type},
                    ],
                }
            ],
            "max_tokens": 256,
        }
        return await self._post_chat_completions(payload, "vision")

    async def _post_chat_completions(self, payload: dict[str, Any], capability: str) -> dict[str, Any]:
        url = f"{self.settings.engine_base_url}/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.settings.engine_api_key}",
            "Content-Type": "application/json",
        }
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            data = response.json()

        content = ""
        choices = data.get("choices") or []
        if choices:
            message = choices[0].get("message") or {}
            content = message.get("content") or ""

        return {
            "capability": capability,
            "engine": "cittamind_live_engine",
            "mode": "production",
            "text": content,
            "raw": {"id": data.get("id"), "usage": data.get("usage")},
        }

    def _mock(self, capability: str, prompt: str, **extra: Any) -> dict[str, Any]:
        return {
            "capability": capability,
            "engine": "cittamind_sandbox_engine",
            "mode": "sandbox",
            "prompt": prompt,
            **extra,
        }
