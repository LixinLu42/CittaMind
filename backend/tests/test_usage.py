from __future__ import annotations

from pathlib import Path

import pytest

from backend.app.config import Settings
from backend.app.schemas import ChatRequest, ConversationMessage
from backend.app.usage import UsageLimitError, UsageTracker, estimate_reservation_points


def settings_for(tmp_path: Path, **overrides) -> Settings:
    values = {
        "data_dir": tmp_path,
        "engine_max_tokens": 2048,
        "usage_cost_multiplier": 2.0,
        "usage_limit_5h_points": 900,
        "usage_limit_daily_points": 1600,
        "usage_limit_weekly_points": 6000,
    }
    values.update(overrides)
    return Settings(**values)


def test_image_reservation_uses_double_cost_multiplier(tmp_path: Path) -> None:
    settings = settings_for(tmp_path)
    request = ChatRequest(message="生成一张狗子的图片", capability_id="image_generation")

    points = estimate_reservation_points(settings, request, [])

    assert points >= 8


def test_usage_tracker_reserves_and_settles_points(tmp_path: Path) -> None:
    settings = settings_for(tmp_path)
    tracker = UsageTracker(settings)
    request = ChatRequest(message="你好", capability_id="chat")

    reservation = tracker.reserve(
        request=request,
        conversation_messages=[ConversationMessage(role="user", content="上一轮")],
        session_id="session_usage",
        task_id="task_usage",
    )
    reserved = tracker.snapshot()
    assert reserved.points_used_daily == reservation.points

    settled = tracker.settle(
        reservation,
        request=request,
        engine_result={},
        answer="你好",
        traces=[],
    )

    assert 1 <= settled.points_used_daily <= reservation.points
    assert settled.feature_daily_used["chat"] == 1
    assert (tmp_path / "usage-ledger.jsonl").exists()


def test_usage_tracker_blocks_when_window_limit_is_exceeded(tmp_path: Path) -> None:
    settings = settings_for(tmp_path, usage_limit_5h_points=5, usage_limit_daily_points=5)
    tracker = UsageTracker(settings)
    request = ChatRequest(message="生成一张图片", capability_id="image_generation")

    with pytest.raises(UsageLimitError):
        tracker.reserve(
            request=request,
            conversation_messages=[],
            session_id="session_limited",
            task_id="task_limited",
        )

