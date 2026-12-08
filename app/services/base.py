from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import AsyncSession
from app.core.exceptions import SessionArchivedError, SessionNotFoundError
from app.repositories.session import SessionRepository


class TransactionalService:
    def __init__(self, db: AsyncSession):
        self.db = db

    @asynccontextmanager
    async def _transaction(self) -> AsyncIterator[None]:
        try:
            yield
            await self.db.commit()
        except Exception:
            await self.db.rollback()
            raise


class SessionScopedService(TransactionalService):
    def __init__(self, db):
        super().__init__(db)
        self.sessions = SessionRepository(db)

    async def _get_session(self, session_id, owner_id, for_update: bool = False):
        session = await self.sessions.get_by_id(
            session_id=session_id, owner_id=owner_id, for_update=for_update)
        if session is None:
            raise SessionNotFoundError()           # also covers "not yours": existence never leaks
        return session

    async def _get_open_session(self, session_id, owner_id, for_update: bool = False):
        session = await self._get_session(session_id, owner_id, for_update)
        if session.archived_at is not None:
            raise SessionArchivedError()
        return session