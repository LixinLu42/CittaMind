from __future__ import annotations

from pathlib import Path
from typing import Any


def run_runtime_task(prompt: str, runtime_path: Path, context: dict[str, Any] | None = None) -> dict[str, Any]:
    """Return a sandbox result through the future subprocess boundary."""

    runtime_exists = runtime_path.exists()
    return {
        "mode": "sandbox",
        "runtime_path": str(runtime_path),
        "runtime_exists": runtime_exists,
        "prompt": prompt,
        "context": context or {},
        "summary": "Local runtime boundary is ready. Live execution is intentionally deferred.",
    }
