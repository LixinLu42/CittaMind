from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import os
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parents[2]
ROOT_DIR = PROJECT_DIR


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


def _first_env(*names: str, default: str = "") -> str:
    for name in names:
        value = os.getenv(name)
        if value:
            return value
    return default


def _first_env_bool(*names: str, default: bool = False) -> bool:
    for name in names:
        value = os.getenv(name)
        if value is not None:
            return value.strip().lower() in {"1", "true", "yes", "on"}
    return default


@dataclass(frozen=True)
class Settings:
    project_name: str = "CittaMind"
    backend_host: str = "127.0.0.1"
    backend_port: int = 8100
    frontend_port: int = 10003
    cors_origins: tuple[str, ...] = (
        "http://127.0.0.1:10003",
        "http://localhost:10003",
    )
    engine_api_key: str = ""
    engine_group_id: str = ""
    engine_base_url: str = "https://api.minimax.io/v1"
    engine_default_model: str = "MiniMax-M3"
    engine_max_tokens: int = 2048
    live_engine_enabled: bool = False
    capability_api_host: str = "https://api.minimaxi.com"
    token_plan_mcp_command: str = ""
    local_runtime_path: Path = PROJECT_DIR / "vendor"
    data_dir: Path = PROJECT_DIR / "backend" / "app" / "data"

    @property
    def live_engine_configured(self) -> bool:
        return bool(self.engine_api_key and self.engine_base_url and self.engine_default_model)

    @property
    def generated_dir(self) -> Path:
        return self.data_dir / "generated"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    _load_dotenv(PROJECT_DIR / ".env")

    backend_host = os.getenv("BACKEND_HOST", "127.0.0.1")
    backend_port = int(os.getenv("BACKEND_PORT", "8100"))
    frontend_port = int(os.getenv("FRONTEND_PORT", "10003"))
    base_url = _first_env("CITTAMIND_ENGINE_BASE_URL", default="https://api.minimax.io/v1").rstrip("/")
    capability_api_host = _first_env(
        "CITTAMIND_CAPABILITY_API_HOST",
        "MINIMAX_API_HOST",
        default="https://api.minimaxi.com",
    ).rstrip("/")
    default_model = _first_env("CITTAMIND_ENGINE_DEFAULT_MODEL", default="MiniMax-M3")
    max_tokens = int(os.getenv("CITTAMIND_ENGINE_MAX_TOKENS", "2048"))
    runtime_path = Path(_first_env("CITTAMIND_LOCAL_RUNTIME_PATH", default="./vendor"))
    data_dir = Path(os.getenv("CITTAMIND_DATA_DIR", "./backend/app/data"))

    if not runtime_path.is_absolute():
        runtime_path = PROJECT_DIR / runtime_path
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
        engine_api_key=_first_env("CITTAMIND_ENGINE_API_KEY"),
        engine_group_id=_first_env("CITTAMIND_ENGINE_GROUP_ID"),
        engine_base_url=base_url,
        engine_default_model=default_model,
        engine_max_tokens=max_tokens,
        live_engine_enabled=_first_env_bool("CITTAMIND_ENABLE_LIVE_ENGINE", default=False),
        capability_api_host=capability_api_host,
        token_plan_mcp_command=os.getenv("CITTAMIND_TOKEN_PLAN_MCP_COMMAND", ""),
        local_runtime_path=runtime_path,
        data_dir=data_dir,
    )
