from __future__ import annotations

from pathlib import Path
from typing import Any

from backend.app.config import Settings
from integration.cc_mini_wrapper.runner import run_cc_mini_task


class CcMiniClient:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    @property
    def vendor_path(self) -> Path:
        return self.settings.cc_mini_vendor_path

    async def run_task(self, prompt: str, context: dict[str, Any] | None = None) -> dict[str, Any]:
        return run_cc_mini_task(
            prompt=prompt,
            vendor_path=self.vendor_path,
            context=context or {},
        )
