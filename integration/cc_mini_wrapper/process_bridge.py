from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ProcessBridgePlan:
    vendor_path: Path
    command: list[str]
    cwd: Path


def build_future_cli_plan(vendor_path: Path, prompt: str) -> ProcessBridgePlan:
    return ProcessBridgePlan(
        vendor_path=vendor_path,
        command=["python", "-m", "cc_mini", prompt],
        cwd=vendor_path,
    )
