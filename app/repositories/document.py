from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.document import DocStatus, Document, IngestionJob, JobStatus


class DocumentRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def add_many(self, docs: list[Document]) -> None:
        self.db.add_all(docs)
        await self.db.flush()

    async def delete(self, doc: Document) -> None:
        await self.db.delete(doc)
        await self.db.flush()

    async def find_by_hashes(self, session_id: UUID, hashes: set[str]) -> dict[str, Document]:
        if not hashes:
            return {}
        rows = await self.db.scalars(select(Document).where(
            Document.session_id == session_id, Document.sha256.in_(hashes)))
        return {d.sha256: d for d in rows}

    async def list_for_session(self, session_id: UUID) -> list[Document]:
        rows = await self.db.scalars(
            select(Document).where(Document.session_id == session_id).order_by(Document.created_at))
        return list(rows)

    async def update(self, doc_id: UUID, **fields) -> None:
        await self.db.execute(update(Document).where(Document.id == doc_id).values(**fields))

    async def statuses_for_job(self, job_id: UUID) -> list[str]:
        rows = await self.db.scalars(select(Document.status).where(Document.job_id == job_id))
        return list(rows)

    async def fail_unfinished(self, job_id: UUID, error: str) -> None:
        await self.db.execute(
            update(Document)
            .where(Document.job_id == job_id, Document.status.in_(DocStatus.ACTIVE))
            .values(status=DocStatus.FAILED, error=error))

    async def count_ready(self, session_id: UUID) -> int:
        return await self.db.scalar(
            select(func.count()).select_from(Document)
            .where(Document.session_id == session_id, Document.status == DocStatus.READY)) or 0


class IngestionJobRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, session_id: UUID) -> IngestionJob:
        job = IngestionJob(session_id=session_id)
        self.db.add(job)
        await self.db.flush()                # raises IntegrityError if another job is active
        return job

    async def get_with_documents(self, job_id: UUID) -> IngestionJob | None:
        # populate_existing: bulk UPDATEs don't refresh objects already in the session
        return await self.db.scalar(
            select(IngestionJob).where(IngestionJob.id == job_id)
            .options(selectinload(IngestionJob.documents))
            .execution_options(populate_existing=True))

    async def active_for_session(self, session_id: UUID) -> IngestionJob | None:
        return await self.db.scalar(select(IngestionJob).where(
            IngestionJob.session_id == session_id, IngestionJob.status.in_(JobStatus.ACTIVE)))

    async def mark(self, job_id: UUID, status: str, **fields) -> None:
        await self.db.execute(
            update(IngestionJob).where(IngestionJob.id == job_id).values(status=status, **fields))

    async def fail_stuck(self) -> int:
        """At startup: jobs left active by a crash or restart can never finish."""
        stuck = list(await self.db.scalars(
            select(IngestionJob.id).where(IngestionJob.status.in_(JobStatus.ACTIVE))))
        if stuck:
            await self.db.execute(
                update(Document).where(Document.job_id.in_(stuck), Document.status.in_(DocStatus.ACTIVE))
                .values(status=DocStatus.FAILED, error="interrupted by restart"))
            await self.db.execute(
                update(IngestionJob).where(IngestionJob.id.in_(stuck))
                .values(status=JobStatus.FAILED, error="interrupted by restart",
                        finished_at=datetime.now(timezone.utc)))
        return len(stuck)