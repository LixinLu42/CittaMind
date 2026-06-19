from __future__ import annotations

from pathlib import Path
from typing import Any


def run_cc_mini_task(prompt: str, vendor_path: Path, context: dict[str, Any] | None = None) -> dict[str, Any]:
    """Return a mock cc-mini result through the future subprocess boundary."""

    vendor_exists = vendor_path.exists()
    return {
        "mode": "vendored_mock",
        "vendor_path": str(vendor_path),
        "vendor_exists": vendor_exists,
        "prompt": prompt,
        "context": context or {},
        "summary": "cc-mini wrapper boundary is ready. Real subprocess execution is intentionally deferred.",
    }
