from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, status

from app.api.dependencies import ChatServiceDep, CurrentUserId
from app.schemas.chat import ChatMessageOut, ChatReply, ChatRequest

router = APIRouter(prefix="/sessions/{session_id}/chat", tags=["Chat"])


@router.post("/messages", response_model=ChatReply, status_code=status.HTTP_201_CREATED)
async def send_message(
    session_id: UUID,
    payload: ChatRequest,
    owner_id: CurrentUserId,
    service: ChatServiceDep,
) -> ChatReply:
    user_message, assistant_message = await service.send_message(session_id, owner_id, payload.content)
    return ChatReply(
        user_message=ChatMessageOut.model_validate(user_message),
        assistant_message=ChatMessageOut.model_validate(assistant_message),
    )


@router.get("/messages", response_model=list[ChatMessageOut])
async def list_messages(
    session_id: UUID,
    owner_id: CurrentUserId,
    service: ChatServiceDep,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> list[ChatMessageOut]:
    messages = await service.list_messages(session_id, owner_id, limit)
    return [ChatMessageOut.model_validate(m) for m in messages]