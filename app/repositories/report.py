from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import defer

from app.models.report import Report, ReportStatus


class ReportRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, session_id: UUID, company_name: str, progress: dict) -> Report:
        report = Report(session_id=session_id, company_name=company_name, progress=progress)
        self.db.add(report)
        await self.db.flush()                    # raises IntegrityError if one is already active
        return report

    async def get(self, report_id: UUID) -> Report | None:
        return await self.db.scalar(
            select(Report).where(Report.id == report_id)
            .execution_options(populate_existing=True))

    async def get_for_session(self, report_id: UUID, session_id: UUID) -> Report | None:
        report = await self.get(report_id)
        return report if report and report.session_id == session_id else None

    async def list_for_session(self, session_id: UUID, limit: int = 50) -> list[Report]:
        rows = await self.db.scalars(
            select(Report).where(Report.session_id == session_id)
            .options(defer(Report.content))              # list view does not need the full text
            .order_by(Report.created_at.desc()).limit(limit))
        return list(rows)

    async def active_for_session(self, session_id: UUID) -> Report | None:
        return await self.db.scalar(select(Report).where(
            Report.session_id == session_id, Report.status.in_(ReportStatus.ACTIVE)))

    async def mark(self, report_id: UUID, status: str, **fields) -> None:
        await self.db.execute(
            update(Report).where(Report.id == report_id).values(status=status, **fields))

    async def update_progress(self, report_id: UUID, progress: dict) -> None:
        await self.db.execute(update(Report).where(Report.id == report_id).values(progress=progress))

    async def fail_stuck(self) -> int:
        """At startup: reports left active by a crash or restart can never finish."""
        result = await self.db.execute(
            update(Report).where(Report.status.in_(ReportStatus.ACTIVE))
            .values(status=ReportStatus.FAILED, error="interrupted by restart",
                    finished_at=datetime.now(timezone.utc)))
        return result.rowcount or 0
    