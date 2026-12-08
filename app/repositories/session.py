
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.session import Session


class SessionRepository:

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(
        self,
        owner_id: UUID,
        company_name: str,
    ) -> Session:

        session = Session(
            owner_id=owner_id,
            company_name=company_name,
        )

        self.db.add(session)

        await self.db.flush()

        return session

    async def get_by_id(
    self,
    session_id: UUID,
    owner_id: UUID,
    for_update: bool = False,
) -> Session | None:
        query = select(Session).where(
            Session.id == session_id,
            Session.owner_id == owner_id,
            Session.deleted_at.is_(None),
        )

        if for_update:
            query = query.with_for_update()

        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def get_all_by_owner(
        self,
        owner_id: UUID,
        include_archived: bool = False,
    ) -> list[Session]:

        query = select(Session).where(
            Session.owner_id == owner_id,
            Session.deleted_at.is_(None),
        )

        if not include_archived:
            query = query.where(
                Session.archived_at.is_(None)
            )

        query = query.order_by(Session.created_at.desc())

        result = await self.db.execute(query)

        return list(result.scalars().all())

    async def archive(self, session: Session) -> None:

        session.archived_at = datetime.now(timezone.utc)

        await self.db.flush()

    async def restore(self, session: Session) -> None:

        session.archived_at = None

        await self.db.flush()

    async def soft_delete(self, session: Session) -> None:

        session.deleted_at = datetime.now(timezone.utc)

        await self.db.flush()
