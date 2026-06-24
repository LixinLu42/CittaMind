from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, time, timedelta, timezone
import json
import math
import re
from threading import RLock
from typing import Any
from uuid import uuid4
from zoneinfo import ZoneInfo

from backend.app.config import Settings
from backend.app.schemas import Attachment, ChatRequest, ConversationMessage, ToolTrace, UsageQuota


LOCAL_TZ = ZoneInfo("Asia/Shanghai")
MINIMAX_POINTS_PER_YUAN = 1000 / 7

M3_INPUT_YUAN_PER_1M = 2.10
M3_OUTPUT_YUAN_PER_1M = 8.40
M3_CACHE_READ_YUAN_PER_1M = 0.42

IMAGE_YUAN_PER_IMAGE = 0.025
MUSIC_YUAN_PER_SONG = 1.0
VIDEO_YUAN_768P_6S = 2.0
VISION_YUAN_PER_CALL = 0.4
WEB_SEARCH_YUAN_PER_CALL = 0.07
SPEECH_TURBO_YUAN_PER_10K_BILL_CHARS = 2.0

_LEDGER_LOCK = RLock()


@dataclass(frozen=True)
class UsageReservation:
    id: str
    task_id: str
    session_id: str
    capability_id: str
    points: int
    enabled: bool = True


class UsageLimitError(RuntimeError):
    def __init__(self, public_message: str) -> None:
        super().__init__(public_message)
        self.public_message = public_message


class UsageTracker:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.ledger_path = settings.data_dir / "usage-ledger.jsonl"

    def reserve(
        self,
        *,
        request: ChatRequest,
        conversation_messages: list[ConversationMessage],
        session_id: str,
        task_id: str,
    ) -> UsageReservation:
        capability_id = request.capability_id or "chat"
        if not self.settings.usage_enabled:
            return UsageReservation(
                id="",
                task_id=task_id,
                session_id=session_id,
                capability_id=capability_id,
                points=0,
                enabled=False,
            )

        points = estimate_reservation_points(self.settings, request, conversation_messages)
        reservation = UsageReservation(
            id=f"usage_{uuid4().hex[:12]}",
            task_id=task_id,
            session_id=session_id,
            capability_id=capability_id,
            points=points,
        )
        now = datetime.now(timezone.utc)
        with _LEDGER_LOCK:
            records = self._read_records_unlocked()
            self._assert_available_unlocked(records, now, capability_id, points)
            self._append_record_unlocked({
                "id": f"record_{uuid4().hex[:12]}",
                "event": "reserve",
                "reservation_id": reservation.id,
                "task_id": task_id,
                "session_id": session_id,
                "capability_id": capability_id,
                "points": points,
                "unit_delta": 1,
                "created_at": now.isoformat(),
            })
        return reservation

    def settle(
        self,
        reservation: UsageReservation,
        *,
        request: ChatRequest,
        engine_result: dict[str, Any],
        answer: str,
        traces: list[ToolTrace],
    ) -> UsageQuota:
        if not reservation.enabled:
            return self.snapshot()

        actual_points = estimate_actual_points(
            self.settings,
            request=request,
            engine_result=engine_result,
            answer=answer,
            traces=traces,
        )
        delta = actual_points - reservation.points
        with _LEDGER_LOCK:
            self._append_record_unlocked({
                "id": f"record_{uuid4().hex[:12]}",
                "event": "settle",
                "reservation_id": reservation.id,
                "task_id": reservation.task_id,
                "session_id": reservation.session_id,
                "capability_id": reservation.capability_id,
                "points": delta,
                "settled_points": actual_points,
                "unit_delta": 0,
                "created_at": datetime.now(timezone.utc).isoformat(),
            })
        return self.snapshot()

    def release(self, reservation: UsageReservation) -> None:
        if not reservation.enabled or not reservation.id:
            return
        with _LEDGER_LOCK:
            self._append_record_unlocked({
                "id": f"record_{uuid4().hex[:12]}",
                "event": "release",
                "reservation_id": reservation.id,
                "task_id": reservation.task_id,
                "session_id": reservation.session_id,
                "capability_id": reservation.capability_id,
                "points": -reservation.points,
                "unit_delta": -1,
                "created_at": datetime.now(timezone.utc).isoformat(),
            })

    def snapshot(self) -> UsageQuota:
        now = datetime.now(timezone.utc)
        with _LEDGER_LOCK:
            records = self._read_records_unlocked()
        return build_quota_snapshot(self.settings, records, now)

    def _assert_available_unlocked(
        self,
        records: list[dict[str, Any]],
        now: datetime,
        capability_id: str,
        additional_points: int,
    ) -> None:
        quota = build_quota_snapshot(self.settings, records, now)
        feature_limit = quota.feature_daily_limits.get(capability_id)
        if feature_limit is not None and quota.feature_daily_used.get(capability_id, 0) + 1 > feature_limit:
            raise UsageLimitError("当前能力今日额度已用完，请明天再试。")
        if quota.points_used_5h + additional_points > quota.points_limit_5h:
            raise UsageLimitError("当前 5 小时额度不足，请稍后再试。")
        if quota.points_used_daily + additional_points > quota.points_limit_daily:
            raise UsageLimitError("今日额度不足，请明天再试。")
        if quota.points_used_weekly + additional_points > quota.points_limit_weekly:
            raise UsageLimitError("本周额度不足，请下周再试。")

    def _read_records_unlocked(self) -> list[dict[str, Any]]:
        if not self.ledger_path.exists():
            return []
        records: list[dict[str, Any]] = []
        for raw_line in self.ledger_path.read_text(encoding="utf-8").splitlines():
            try:
                item = json.loads(raw_line)
            except json.JSONDecodeError:
                continue
            if isinstance(item, dict):
                records.append(item)
        return records

    def _append_record_unlocked(self, record: dict[str, Any]) -> None:
        self.ledger_path.parent.mkdir(parents=True, exist_ok=True)
        with self.ledger_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n")


def build_quota_snapshot(settings: Settings, records: list[dict[str, Any]], now: datetime) -> UsageQuota:
    now = _aware_utc(now)
    local_now = now.astimezone(LOCAL_TZ)
    start_5h = now - timedelta(hours=5)
    start_daily_local = datetime.combine(local_now.date(), time.min, LOCAL_TZ)
    start_weekly_local = start_daily_local - timedelta(days=local_now.weekday())
    reset_daily = start_daily_local + timedelta(days=1)
    reset_weekly = start_weekly_local + timedelta(days=7)

    points_5h = _sum_points_since(records, start_5h, now)
    points_daily = _sum_points_since(records, start_daily_local.astimezone(timezone.utc), now)
    points_weekly = _sum_points_since(records, start_weekly_local.astimezone(timezone.utc), now)
    reset_5h = _rolling_reset(records, start_5h, now, timedelta(hours=5))
    feature_used = _feature_units_since(records, start_daily_local.astimezone(timezone.utc), now)

    return UsageQuota(
        enabled=settings.usage_enabled,
        multiplier=settings.usage_cost_multiplier,
        points_limit_5h=settings.usage_limit_5h_points,
        points_used_5h=points_5h,
        points_remaining_5h=max(0, settings.usage_limit_5h_points - points_5h),
        points_limit_daily=settings.usage_limit_daily_points,
        points_used_daily=points_daily,
        points_remaining_daily=max(0, settings.usage_limit_daily_points - points_daily),
        points_limit_weekly=settings.usage_limit_weekly_points,
        points_used_weekly=points_weekly,
        points_remaining_weekly=max(0, settings.usage_limit_weekly_points - points_weekly),
        reset_at_5h=reset_5h,
        reset_at_daily=reset_daily.astimezone(timezone.utc),
        reset_at_weekly=reset_weekly.astimezone(timezone.utc),
        feature_daily_limits=dict(settings.usage_feature_daily_limits),
        feature_daily_used=feature_used,
    )


def estimate_reservation_points(
    settings: Settings,
    request: ChatRequest,
    conversation_messages: list[ConversationMessage],
) -> int:
    capability_id = request.capability_id or "chat"
    context_text = "\n".join(message.content for message in conversation_messages[-20:])
    input_tokens = (
        1000
        + estimate_tokens(context_text)
        + estimate_tokens(request.message)
        + estimate_attachment_tokens(request.attachments)
    )
    output_tokens = _reserved_output_tokens(settings, capability_id)
    text_points = text_points_from_tokens(
        settings,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
    )
    media_points = _reserved_media_points(settings, request)
    return max(1, text_points + media_points)


def estimate_actual_points(
    settings: Settings,
    *,
    request: ChatRequest,
    engine_result: dict[str, Any],
    answer: str,
    traces: list[ToolTrace],
) -> int:
    usage = _usage_from_engine_result(engine_result)
    if usage:
        text_points = text_points_from_tokens(
            settings,
            input_tokens=usage.get("input_tokens", 0),
            output_tokens=usage.get("output_tokens", 0) or estimate_tokens(answer),
            cache_read_input_tokens=usage.get("cache_read_input_tokens", 0),
        )
    else:
        input_tokens = 1000 + estimate_tokens(request.message) + estimate_attachment_tokens(request.attachments)
        text_points = text_points_from_tokens(
            settings,
            input_tokens=input_tokens,
            output_tokens=estimate_tokens(answer),
        )
    media_points = _actual_media_points(settings, request, engine_result, traces)
    return max(1, text_points + media_points)


def estimate_tokens(text: str) -> int:
    if not text:
        return 0
    cjk = sum(1 for char in text if _is_cjk(char))
    other = sum(1 for char in text if not _is_cjk(char) and not char.isspace())
    return max(1, math.ceil(cjk * 0.625 + other / 4))


def estimate_attachment_tokens(attachments: list[Attachment]) -> int:
    total = 0
    for attachment in attachments:
        total += 500 if attachment.mime_type.startswith("image/") else 120
        total += estimate_tokens(attachment.name)
    return total


def text_points_from_tokens(
    settings: Settings,
    *,
    input_tokens: int = 0,
    output_tokens: int = 0,
    cache_read_input_tokens: int = 0,
) -> int:
    yuan = (
        max(0, input_tokens) * M3_INPUT_YUAN_PER_1M / 1_000_000
        + max(0, output_tokens) * M3_OUTPUT_YUAN_PER_1M / 1_000_000
        + max(0, cache_read_input_tokens) * M3_CACHE_READ_YUAN_PER_1M / 1_000_000
    )
    return _points_from_yuan(settings, yuan)


def _reserved_output_tokens(settings: Settings, capability_id: str) -> int:
    by_capability = {
        "chat": 1200,
        "coding_agent": 4096,
        "project_automation": 2400,
        "web_research": 2400,
        "vision": 1400,
        "image_generation": 800,
        "video_generation": 800,
        "speech": 600,
        "music": 700,
    }
    return min(settings.engine_max_tokens, by_capability.get(capability_id, 1200))


def _reserved_media_points(settings: Settings, request: ChatRequest) -> int:
    capability_id = request.capability_id or "chat"
    if capability_id == "chat":
        return _inferred_chat_media_points(settings, request)
    if capability_id == "image_generation":
        return _points_from_yuan(settings, IMAGE_YUAN_PER_IMAGE * _requested_image_count(request.message))
    if capability_id == "music":
        return _points_from_yuan(settings, MUSIC_YUAN_PER_SONG)
    if capability_id == "video_generation":
        return _points_from_yuan(settings, VIDEO_YUAN_768P_6S)
    if capability_id == "speech":
        return _speech_points(settings, request.message)
    if capability_id == "vision":
        return _points_from_yuan(settings, VISION_YUAN_PER_CALL)
    if capability_id == "web_research":
        return _points_from_yuan(settings, WEB_SEARCH_YUAN_PER_CALL)
    return 0


def _inferred_chat_media_points(settings: Settings, request: ChatRequest) -> int:
    message = request.message.lower()
    total = 0
    if _mentions_any(message, "图片", "图像", "照片", "画一", "画张", "海报", "image", "picture", "photo", "poster"):
        total += _points_from_yuan(settings, IMAGE_YUAN_PER_IMAGE * _requested_image_count(request.message))
    if _mentions_any(message, "音乐", "歌曲", "配乐", "摇滚", "music", "song", "soundtrack"):
        total += _points_from_yuan(settings, MUSIC_YUAN_PER_SONG)
    if _mentions_any(message, "视频", "video"):
        total += _points_from_yuan(settings, VIDEO_YUAN_768P_6S)
    if _mentions_any(message, "语音", "朗读", "配音", "voice", "speech", "read aloud"):
        total += _speech_points(settings, request.message)
    if request.attachments and any(item.mime_type.startswith("image/") for item in request.attachments):
        total += _points_from_yuan(settings, VISION_YUAN_PER_CALL)
    if _mentions_any(message, "搜索", "联网", "最新", "今天", "新闻", "search", "latest", "current", "today", "news"):
        total += _points_from_yuan(settings, WEB_SEARCH_YUAN_PER_CALL)
    return total


def _actual_media_points(
    settings: Settings,
    request: ChatRequest,
    engine_result: dict[str, Any],
    traces: list[ToolTrace],
) -> int:
    total = 0
    artifacts = list(engine_result.get("artifacts", []))
    tool_names = [trace.tool for trace in traces if trace.status == "success"]

    image_count = sum(1 for artifact in artifacts if getattr(artifact, "kind", "") == "image")
    if "generate_image" in tool_names:
        total += _points_from_yuan(settings, IMAGE_YUAN_PER_IMAGE * max(1, image_count))

    music_count = sum(1 for artifact in artifacts if str(getattr(artifact, "mime_type", "")).startswith("audio/"))
    if "generate_music" in tool_names:
        total += _points_from_yuan(settings, MUSIC_YUAN_PER_SONG * max(1, music_count))

    if "create_video" in tool_names:
        total += _points_from_yuan(settings, VIDEO_YUAN_768P_6S)

    if "synthesize_speech" in tool_names:
        speech_text = _first_trace_input(traces, "synthesize_speech") or request.message
        total += _speech_points(settings, speech_text)

    if "understand_image" in tool_names:
        total += _points_from_yuan(settings, VISION_YUAN_PER_CALL)

    if "web_search" in tool_names:
        total += _points_from_yuan(settings, WEB_SEARCH_YUAN_PER_CALL)

    return total


def _usage_from_engine_result(engine_result: dict[str, Any]) -> dict[str, int]:
    usage = engine_result.get("usage")
    if not isinstance(usage, dict):
        return {}
    output: dict[str, int] = {}
    for key in ("input_tokens", "output_tokens", "cache_read_input_tokens"):
        value = usage.get(key)
        if isinstance(value, (int, float)):
            output[key] = int(value)
    return output


def _speech_points(settings: Settings, text: str) -> int:
    bill_chars = sum(2 if _is_cjk(char) else 1 for char in text if not char.isspace())
    yuan = max(1, bill_chars) * SPEECH_TURBO_YUAN_PER_10K_BILL_CHARS / 10_000
    return _points_from_yuan(settings, yuan)


def _points_from_yuan(settings: Settings, yuan: float) -> int:
    if yuan <= 0:
        return 0
    return max(1, math.ceil(yuan * MINIMAX_POINTS_PER_YUAN * settings.usage_cost_multiplier))


def _requested_image_count(message: str) -> int:
    lowered = message.lower()
    digit_match = re.search(r"\b([1-4])\b", lowered)
    if digit_match:
        return int(digit_match.group(1))
    chinese_counts = {"一": 1, "两": 2, "二": 2, "三": 3, "四": 4}
    for char, count in chinese_counts.items():
        if f"{char}张" in lowered or f"{char}幅" in lowered:
            return count
    return 1


def _mentions_any(message: str, *keywords: str) -> bool:
    return any(keyword in message for keyword in keywords)


def _first_trace_input(traces: list[ToolTrace], tool_name: str) -> str:
    for trace in traces:
        if trace.tool == tool_name:
            return trace.input_summary
    return ""


def _sum_points_since(records: list[dict[str, Any]], start: datetime, now: datetime) -> int:
    total = 0
    for record in records:
        created_at = _record_time(record)
        if created_at is None or created_at < start or created_at > now:
            continue
        value = record.get("points", 0)
        if isinstance(value, (int, float)):
            total += int(value)
    return max(0, total)


def _feature_units_since(records: list[dict[str, Any]], start: datetime, now: datetime) -> dict[str, int]:
    counts: dict[str, int] = {}
    for record in records:
        created_at = _record_time(record)
        if created_at is None or created_at < start or created_at > now:
            continue
        capability_id = str(record.get("capability_id") or "")
        unit_delta = record.get("unit_delta", 0)
        if not capability_id or not isinstance(unit_delta, (int, float)):
            continue
        counts[capability_id] = counts.get(capability_id, 0) + int(unit_delta)
    return {key: max(0, value) for key, value in counts.items()}


def _rolling_reset(
    records: list[dict[str, Any]],
    start: datetime,
    now: datetime,
    window: timedelta,
) -> datetime:
    positive_times: list[datetime] = []
    for record in records:
        created_at = _record_time(record)
        points = record.get("points", 0)
        if created_at is None or created_at < start or created_at > now:
            continue
        if isinstance(points, (int, float)) and points > 0:
            positive_times.append(created_at)
    if not positive_times:
        return now
    return min(positive_times) + window


def _record_time(record: dict[str, Any]) -> datetime | None:
    raw = record.get("created_at")
    if not isinstance(raw, str):
        return None
    try:
        return _aware_utc(datetime.fromisoformat(raw))
    except ValueError:
        return None


def _aware_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _is_cjk(char: str) -> bool:
    return "\u4e00" <= char <= "\u9fff"
