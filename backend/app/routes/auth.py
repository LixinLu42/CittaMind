from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request, Response, status

from backend.app.auth import (
    AUTH_COOKIE_NAME,
    AUTH_USERNAME,
    authenticate,
    clear_auth_cookie,
    create_session_token,
    set_auth_cookie,
    verify_session_token,
)
from backend.app.config import get_settings
from backend.app.schemas import AuthSession, LoginRequest


router = APIRouter(prefix="/api/auth", tags=["auth"])


def _request_settings(request: Request):
    return getattr(request.app.state, "settings", get_settings())


@router.post("/login", response_model=AuthSession)
async def login(credentials: LoginRequest, request: Request, response: Response) -> AuthSession:
    if not authenticate(credentials.username, credentials.password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    set_auth_cookie(response, request, create_session_token(_request_settings(request)))
    return AuthSession(authenticated=True, username=AUTH_USERNAME)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(response: Response) -> None:
    clear_auth_cookie(response)


@router.get("/session", response_model=AuthSession)
async def session(request: Request) -> AuthSession:
    if not verify_session_token(request.cookies.get(AUTH_COOKIE_NAME), _request_settings(request)):
        return AuthSession(authenticated=False)
    return AuthSession(authenticated=True, username=AUTH_USERNAME)
