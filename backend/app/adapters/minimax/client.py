from __future__ import annotations

from typing import Any

import httpx

from backend.app.config import Settings


class MiniMaxClient:
    """MiniMax provider adapter.

    The adapter defaults to mock mode. Real calls require both a local API key
    and MINIMAX_ENABLE_REAL_CALLS=true, which prevents accidental token spend.
    """

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    @property
    def can_call_real_provider(self) -> bool:
        return self.settings.minimax_configured and self.settings.minimax_enable_real_calls

    async def chat(self, prompt: str, *, use_real_provider: bool = False) -> dict[str, Any]:
        if use_real_provider and self.can_call_real_provider:
            return await self._real_chat(prompt)
        return self._mock("chat", prompt, text="Mock MiniMax chat response ready.")

    async def vision(self, prompt: str, inputs: dict[str, Any] | None = None, *, use_real_provider: bool = False) -> dict[str, Any]:
        inputs = inputs or {}
        if use_real_provider and self.can_call_real_provider and inputs.get("image_url"):
            return await self._real_chat_with_media(prompt, "image_url", inputs["image_url"])
        return self._mock("vision", prompt, observation="Mock vision result with image reasoning placeholder.")

    async def image_generation(self, prompt: str, *, use_real_provider: bool = False) -> dict[str, Any]:
        return self._mock(
            "image_generation",
            prompt,
            asset_url="mock://minimax/image-generation",
            note="Real image generation is wired as a provider boundary and disabled by default.",
        )

    async def video_generation(self, prompt: str, *, use_real_provider: bool = False) -> dict[str, Any]:
        return self._mock(
            "video_generation",
            prompt,
            asset_url="mock://minimax/video-generation",
            note="Real video generation should run through the adapter after API contract confirmation.",
        )

    async def speech(self, prompt: str, *, use_real_provider: bool = False) -> dict[str, Any]:
        return self._mock(
            "speech",
            prompt,
            asset_url="mock://minimax/speech",
            note="Speech synthesis is exposed as a capability entry point.",
        )

    async def music(self, prompt: str, *, use_real_provider: bool = False) -> dict[str, Any]:
        return self._mock(
            "music",
            prompt,
            asset_url="mock://minimax/music",
            note="Music generation is exposed as a capability entry point.",
        )

    async def web_research(self, query: str, *, use_real_provider: bool = False) -> dict[str, Any]:
        return {
            "capability": "web_research",
            "provider": "cittamind_web_research_mock",
            "mode": "mock",
            "query": query,
            "results": [
                {
                    "title": "Local MVP web research placeholder",
                    "url": "mock://web-research/local",
                    "snippet": "The runtime keeps web research behind a tool boundary until a real search provider is selected.",
                }
            ],
        }

    async def _real_chat(self, prompt: str) -> dict[str, Any]:
        payload = {
            "model": self.settings.minimax_default_model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 256,
        }
        return await self._post_chat_completions(payload, "chat")

    async def _real_chat_with_media(self, prompt: str, media_type: str, url: str) -> dict[str, Any]:
        payload = {
            "model": self.settings.minimax_default_model,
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
        url = f"{self.settings.minimax_base_url}/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.settings.minimax_api_key}",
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
            "provider": "minimax",
            "mode": "real",
            "model": data.get("model", self.settings.minimax_default_model),
            "text": content,
            "raw": {"id": data.get("id"), "usage": data.get("usage")},
        }

    def _mock(self, capability: str, prompt: str, **extra: Any) -> dict[str, Any]:
        return {
            "capability": capability,
            "provider": "minimax_mock",
            "mode": "mock",
            "prompt": prompt,
            **extra,
        }
