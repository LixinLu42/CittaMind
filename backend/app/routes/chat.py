from __future__ import annotations

import asyncio
import json
import logging

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from backend.app.agent_runtime.runtime import AgentRuntime
from backend.app.config import get_settings
from backend.app.schemas import ChatRequest, ChatResponse
from backend.app.usage import UsageLimitError

router = APIRouter(prefix="/api", tags=["chat"])
SSE_KEEPALIVE_SECONDS = 10.0
logger = logging.getLogger(__name__)


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    runtime = AgentRuntime(get_settings())
    try:
        return await runtime.chat(request)
    except UsageLimitError as exc:
        raise HTTPException(status_code=429, detail=exc.public_message) from exc


def _sse(event: str, payload: object) -> str:
    return f"event: {event}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"


@router.post("/chat/stream")
async def chat_stream(request: ChatRequest) -> StreamingResponse:
    async def events():
        queue: asyncio.Queue[tuple[str, object]] = asyncio.Queue()
        stream_open = True

        async def progress(event: str, payload: dict[str, object]) -> None:
            if stream_open:
                await queue.put((event, payload))

        async def run() -> None:
            try:
                response = await AgentRuntime(get_settings()).chat(request, progress=progress)
                if stream_open:
                    await queue.put(("complete", response.model_dump(mode="json")))
            except UsageLimitError as exc:
                if stream_open:
                    await queue.put(("error", {"message": exc.public_message}))
            except Exception:
                logger.exception(
                    "Chat stream failed session_id=%s message_prefix=%r",
                    request.session_id,
                    request.message[:120],
                )
                if stream_open:
                    await queue.put(("error", {"message": "智能服务暂时不可用，请稍后重试。"}))

        producer = asyncio.create_task(run())
        try:
            while True:
                try:
                    event, payload = await asyncio.wait_for(queue.get(), timeout=SSE_KEEPALIVE_SECONDS)
                except asyncio.TimeoutError:
                    yield ": keepalive\n\n"
                    continue
                yield _sse(event, payload)
                if event in {"complete", "error"}:
                    break
        finally:
            stream_open = False
            if not producer.done():
                logger.info(
                    "Chat stream client disconnected; background run continues session_id=%s message_prefix=%r",
                    request.session_id,
                    request.message[:120],
                )

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
