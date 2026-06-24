from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import time

from fastapi import Request, Response

from backend.app.config import Settings, get_settings


AUTH_COOKIE_NAME = "cittamind_session"
AUTH_USERNAME = "meta123"
AUTH_PASSWORD = "meta123"
SESSION_MAX_AGE_SECONDS = 7 * 24 * 60 * 60


def authenticate(username: str, password: str) -> bool:
    return secrets.compare_digest(username, AUTH_USERNAME) and secrets.compare_digest(password, AUTH_PASSWORD)


def create_session_token(settings: Settings | None = None, now: int | None = None) -> str:
    settings = settings or get_settings()
    expires_at = int(now if now is not None else time.time()) + SESSION_MAX_AGE_SECONDS
    payload = f"{AUTH_USERNAME}:{expires_at}"
    encoded = base64.urlsafe_b64encode(payload.encode("utf-8")).decode("ascii").rstrip("=")
    signature = _sign(encoded, settings)
    return f"{encoded}.{signature}"


def verify_session_token(token: str | None, settings: Settings | None = None, now: int | None = None) -> bool:
    if not token or "." not in token:
        return False
    settings = settings or get_settings()
    encoded, signature = token.split(".", 1)
    expected = _sign(encoded, settings)
    if not hmac.compare_digest(signature, expected):
        return False

    try:
        payload = base64.urlsafe_b64decode(f"{encoded}{'=' * (-len(encoded) % 4)}").decode("utf-8")
        username, expires_at_text = payload.rsplit(":", 1)
        expires_at = int(expires_at_text)
    except (ValueError, UnicodeDecodeError):
        return False

    if username != AUTH_USERNAME:
        return False
    return expires_at > int(now if now is not None else time.time())


def set_auth_cookie(response: Response, request: Request, token: str) -> None:
    response.set_cookie(
        key=AUTH_COOKIE_NAME,
        value=token,
        max_age=SESSION_MAX_AGE_SECONDS,
        httponly=True,
        secure=request.url.scheme == "https",
        samesite="lax",
        path="/",
    )


def clear_auth_cookie(response: Response) -> None:
    response.delete_cookie(AUTH_COOKIE_NAME, path="/")


def _sign(encoded_payload: str, settings: Settings) -> str:
    secret = settings.auth_secret or settings.engine_api_key or "cittamind-local-auth-secret"
    return hmac.new(secret.encode("utf-8"), encoded_payload.encode("utf-8"), hashlib.sha256).hexdigest()
