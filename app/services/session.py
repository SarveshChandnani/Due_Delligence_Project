
from contextlib import asynccontextmanager
from collections.abc import AsyncIterator
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import (
    SessionAlreadyArchivedError,
    SessionNotArchivedError,
    SessionNotFoundError,
)
from app.models.session import Session
from app.repositories.session import SessionRepository


class SessionService:

    def __init__(self, db: AsyncSession):
        self.db = db
        self.repository = SessionRepository(db)

    @asynccontextmanager
    async def _transaction(self) -> AsyncIterator[None]:
        """
        Own the transaction for a write operation.

        Commit when the operation succeeds.
        Roll back when any exception occurs.
        """
        try:
            yield
            await self.db.commit()
        except Exception:
            await self.db.rollback()
            raise

    async def create_session(
        self,
        owner_id: UUID,
        company_name: str,
    ) -> Session:
        async with self._transaction():
            session = await self.repository.create(
                owner_id=owner_id,
                company_name=company_name.strip(),
            )

            # Load server-generated values such as created_at.
            await self.db.refresh(session)

        return session

    async def get_session(
        self,
        session_id: UUID,
        owner_id: UUID,
    ) -> Session:
        session = await self.repository.get_by_id(
            session_id=session_id,
            owner_id=owner_id,
        )

        if session is None:
            raise SessionNotFoundError()

        return session

    async def list_sessions(
        self,
        owner_id: UUID,
        include_archived: bool = False,
    ) -> list[Session]:
        return await self.repository.get_all_by_owner(
            owner_id=owner_id,
            include_archived=include_archived,
        )

    async def archive_session(
        self,
        session_id: UUID,
        owner_id: UUID,
    ) -> Session:
        async with self._transaction():
            session = await self.repository.get_by_id(
                session_id=session_id,
                owner_id=owner_id,
                for_update=True,
            )

            if session is None:
                raise SessionNotFoundError()

            if session.archived_at is not None:
                raise SessionAlreadyArchivedError()

            await self.repository.archive(session)
            await self.db.refresh(session)

        return session

    async def restore_session(
        self,
        session_id: UUID,
        owner_id: UUID,
    ) -> Session:
        async with self._transaction():
            session = await self.repository.get_by_id(
                session_id=session_id,
                owner_id=owner_id,
                for_update=True,
            )

            if session is None:
                raise SessionNotFoundError()

            if session.archived_at is None:
                raise SessionNotArchivedError()

            await self.repository.restore(session)
            await self.db.refresh(session)

        return session

    async def delete_session(
        self,
        session_id: UUID,
        owner_id: UUID,
    ) -> None:
        async with self._transaction():
            session = await self.repository.get_by_id(
                session_id=session_id,
                owner_id=owner_id,
                for_update=True,
            )

            if session is None:
                raise SessionNotFoundError()

            await self.repository.soft_delete(session)
