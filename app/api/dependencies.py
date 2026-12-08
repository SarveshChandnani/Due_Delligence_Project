from typing import Annotated
from uuid import UUID

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.dependencies import get_db
from app.services.session import SessionService
from app.services.ingestion import IngestionService
from typing import Annotated, Any

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.dependencies import get_db
from app.services.chat import ChatService
from app.services.report import ReportService



# Temporary development identity.
# Replace this with JWT-based authentication later.
DEV_USER_ID = UUID("00000000-0000-0000-0000-000000000001")


async def get_current_user_id() -> UUID:
    return DEV_USER_ID


def get_session_service(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> SessionService:
    return SessionService(db)

def get_ingestion_service(db: Annotated[AsyncSession, Depends(get_db)]) -> IngestionService:
    return IngestionService(db)

def get_graph(request: Request) -> Any:
    return request.app.state.graph





def get_chat_service(db: Annotated[AsyncSession, Depends(get_db)], graph: Annotated[Any, Depends(get_graph)]) -> ChatService:
    return ChatService(db, graph)


def get_report_service(db: Annotated[AsyncSession, Depends(get_db)]) -> ReportService:
    return ReportService(db)


# Reusable dependency types
CurrentUserId = Annotated[UUID, Depends(get_current_user_id)]
SessionServiceDep = Annotated[SessionService, Depends(get_session_service)]
IngestionServiceDep = Annotated[IngestionService, Depends(get_ingestion_service)]
ChatServiceDep = Annotated[ChatService, Depends(get_chat_service)]
ReportServiceDep = Annotated[ReportService, Depends(get_report_service)]
GraphDep = Annotated[Any, Depends(get_graph)]