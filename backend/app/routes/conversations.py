from __future__ import annotations

from fastapi import APIRouter, HTTPException, Response, status

from backend.app.schemas import (
    AppendConversationMessageRequest,
    Conversation,
    ConversationMessage,
    ConversationsResponse,
    CreateConversationRequest,
    UpdateConversationRequest,
)
from backend.app.storage import get_conversation_store

router = APIRouter(prefix="/api/conversations", tags=["conversations"])


@router.get("", response_model=ConversationsResponse)
async def list_conversations() -> ConversationsResponse:
    return ConversationsResponse(conversations=get_conversation_store().list())


@router.post("", response_model=Conversation, status_code=status.HTTP_201_CREATED)
async def create_conversation(request: CreateConversationRequest) -> Conversation:
    return get_conversation_store().create(request.title, request.project_id)


@router.get("/{session_id}", response_model=Conversation)
async def get_conversation(session_id: str) -> Conversation:
    conversation = get_conversation_store().get(session_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conversation


@router.patch("/{session_id}", response_model=Conversation)
async def update_conversation(session_id: str, request: UpdateConversationRequest) -> Conversation:
    conversation = get_conversation_store().rename(session_id, request.title)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conversation


@router.post("/{session_id}/messages", response_model=Conversation)
async def append_conversation_message(
    session_id: str, request: AppendConversationMessageRequest
) -> Conversation:
    store = get_conversation_store()
    if store.get(session_id) is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return store.append(
        session_id,
        ConversationMessage(
            role=request.role,
            content=request.content,
            attachments=request.attachments,
            artifacts=request.artifacts,
            task_id=request.task_id,
        ),
    )


@router.delete("/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_conversation(session_id: str) -> Response:
    if not get_conversation_store().delete(session_id):
        raise HTTPException(status_code=404, detail="Conversation not found")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
