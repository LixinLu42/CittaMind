from __future__ import annotations

from pathlib import Path
from typing import Any

from backend.app.config import Settings
from integration.runtime_wrapper.runner import run_runtime_task


class EngineeringRuntimeClient:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    @property
    def runtime_path(self) -> Path:
        return self.settings.local_runtime_path

    async def run_task(self, prompt: str, context: dict[str, Any] | None = None) -> dict[str, Any]:
        return run_runtime_task(
            prompt=prompt,
            runtime_path=self.runtime_path,
            context=context or {},
        )
