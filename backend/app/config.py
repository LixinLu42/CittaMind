from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import os
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[2]
PROJECT_DIR = ROOT_DIR.parent


def _load_dotenv(path: Path) -> None:
    if not path.exists():
        return

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


def _env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    project_name: str = "CittaMind"
    backend_host: str = "127.0.0.1"
    backend_port: int = 8100
    frontend_port: int = 3100
    cors_origins: tuple[str, ...] = (
        "http://127.0.0.1:3100",
        "http://localhost:3100",
    )
    minimax_api_key: str = ""
    minimax_group_id: str = ""
    minimax_base_url: str = "https://api.minimax.io"
    minimax_default_model: str = "MiniMax-M3"
    minimax_enable_real_calls: bool = False
    cc_mini_vendor_path: Path = PROJECT_DIR / "vendor" / "cc-mini"
    data_dir: Path = PROJECT_DIR / "backend" / "app" / "data"

    @property
    def minimax_configured(self) -> bool:
        return bool(self.minimax_api_key)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    _load_dotenv(PROJECT_DIR / ".env")

    backend_host = os.getenv("BACKEND_HOST", "127.0.0.1")
    backend_port = int(os.getenv("BACKEND_PORT", "8100"))
    frontend_port = int(os.getenv("FRONTEND_PORT", "3100"))
    base_url = os.getenv("MINIMAX_BASE_URL", "https://api.minimax.io").rstrip("/")
    default_model = os.getenv("MINIMAX_DEFAULT_MODEL") or "MiniMax-M3"
    vendor_path = Path(os.getenv("CC_MINI_VENDOR_PATH", "./vendor/cc-mini"))
    data_dir = Path(os.getenv("CITTAMIND_DATA_DIR", "./backend/app/data"))

    if not vendor_path.is_absolute():
        vendor_path = PROJECT_DIR / vendor_path
    if not data_dir.is_absolute():
        data_dir = PROJECT_DIR / data_dir

    return Settings(
        backend_host=backend_host,
        backend_port=backend_port,
        frontend_port=frontend_port,
        cors_origins=(
            f"http://127.0.0.1:{frontend_port}",
            f"http://localhost:{frontend_port}",
        ),
        minimax_api_key=os.getenv("MINIMAX_API_KEY", ""),
        minimax_group_id=os.getenv("MINIMAX_GROUP_ID", ""),
        minimax_base_url=base_url,
        minimax_default_model=default_model,
        minimax_enable_real_calls=_env_bool("MINIMAX_ENABLE_REAL_CALLS", False),
        cc_mini_vendor_path=vendor_path,
        data_dir=data_dir,
    )
