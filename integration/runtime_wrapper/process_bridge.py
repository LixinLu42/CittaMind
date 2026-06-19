from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ProcessBridgePlan:
    runtime_path: Path
    command: list[str]
    cwd: Path


def build_future_cli_plan(runtime_path: Path, prompt: str) -> ProcessBridgePlan:
    return ProcessBridgePlan(
        runtime_path=runtime_path,
        command=["python", "-m", "runtime_cli", prompt],
        cwd=runtime_path,
    )
