from __future__ import annotations

import asyncio

import httpx


def test_api_requires_fixed_account_login() -> None:
    async def scenario() -> None:
        from backend.app.main import app

        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            health = await client.get("/api/health")
            assert health.status_code == 200

            blocked = await client.get("/api/conversations")
            assert blocked.status_code == 401

            bad_login = await client.post("/api/auth/login", json={"username": "meta123", "password": "wrong"})
            assert bad_login.status_code == 401

            login = await client.post("/api/auth/login", json={"username": "meta123", "password": "meta123"})
            assert login.status_code == 200
            assert login.json() == {"authenticated": True, "username": "meta123"}

            session = await client.get("/api/auth/session")
            assert session.json() == {"authenticated": True, "username": "meta123"}

            allowed = await client.get("/api/conversations")
            assert allowed.status_code == 200

            quota = await client.get("/api/usage")
            assert quota.status_code == 200
            assert quota.json()["points_remaining_daily"] >= 0

            logout = await client.post("/api/auth/logout")
            assert logout.status_code == 204

            blocked_again = await client.get("/api/conversations")
            assert blocked_again.status_code == 401

    asyncio.run(scenario())
