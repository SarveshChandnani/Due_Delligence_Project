
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, status

from app.api.dependencies import (
    CurrentUserId,
    SessionServiceDep,
)
from app.schemas.session import SessionCreate, SessionResponse


router = APIRouter(
    prefix="/sessions",
    tags=["Sessions"],
)


@router.post(
    "",
    response_model=SessionResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_session(
    payload: SessionCreate,
    owner_id: CurrentUserId,
    service: SessionServiceDep,
) -> SessionResponse:
    session = await service.create_session(
        owner_id=owner_id,
        company_name=payload.company_name,
    )
    return SessionResponse.model_validate(session)


@router.get(
    "",
    response_model=list[SessionResponse],
)
async def list_sessions(
    owner_id: CurrentUserId,
    service: SessionServiceDep,
    include_archived: Annotated[bool, Query()] = False,
) -> list[SessionResponse]:
    sessions = await service.list_sessions(
        owner_id=owner_id,
        include_archived=include_archived,
    )
    return [
        SessionResponse.model_validate(session)
        for session in sessions
    ]


@router.get(
    "/{session_id}",
    response_model=SessionResponse,
)
async def get_session(
    session_id: UUID,
    owner_id: CurrentUserId,
    service: SessionServiceDep,
) -> SessionResponse:
    session = await service.get_session(
        session_id=session_id,
        owner_id=owner_id,
    )
    return SessionResponse.model_validate(session)


@router.patch(
    "/{session_id}/archive",
    response_model=SessionResponse,
)
async def archive_session(
    session_id: UUID,
    owner_id: CurrentUserId,
    service: SessionServiceDep,
) -> SessionResponse:
    session = await service.archive_session(
        session_id=session_id,
        owner_id=owner_id,
    )
    return SessionResponse.model_validate(session)


@router.patch(
    "/{session_id}/restore",
    response_model=SessionResponse,
)
async def restore_session(
    session_id: UUID,
    owner_id: CurrentUserId,
    service: SessionServiceDep,
) -> SessionResponse:
    session = await service.restore_session(
        session_id=session_id,
        owner_id=owner_id,
    )
    return SessionResponse.model_validate(session)


@router.delete(
    "/{session_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_session(
    session_id: UUID,
    owner_id: CurrentUserId,
    service: SessionServiceDep,
) -> None:
    await service.delete_session(
        session_id=session_id,
        owner_id=owner_id,
    )
