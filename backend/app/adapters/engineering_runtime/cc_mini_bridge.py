from __future__ import annotations

from dataclasses import dataclass
import importlib
from pathlib import Path
import sys
from types import ModuleType

from backend.app.config import Settings


@dataclass(frozen=True)
class CcMiniModules:
    engine: ModuleType
    permissions: ModuleType
    session: ModuleType


def load_cc_mini(settings: Settings) -> CcMiniModules:
    source_dir = _source_dir(settings.local_runtime_path)
    if not source_dir.exists():
        raise RuntimeError("The local conversation runtime is unavailable.")

    source = str(source_dir)
    if source not in sys.path:
        sys.path.insert(0, source)

    session_module = importlib.import_module("core.session")
    session_module._SESSIONS_ROOT = settings.data_dir / "sessions"
    return CcMiniModules(
        engine=importlib.import_module("core.engine"),
        permissions=importlib.import_module("core.permissions"),
        session=session_module,
    )


def _source_dir(runtime_path: Path) -> Path:
    candidates = (
        runtime_path / "cc-mini" / "cc-mini-main" / "src",
        runtime_path / "cc-mini-main" / "src",
        runtime_path / "src",
    )
    for candidate in candidates:
        if (candidate / "core" / "engine.py").exists():
            return candidate
    return candidates[0]
