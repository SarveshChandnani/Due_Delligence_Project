from uuid import UUID

from sqlalchemy.exc import IntegrityError

from app.core.exceptions import ReportAlreadyRunningError, ReportNotFoundError, ReportNotReadyError
from app.graph.constants import STAGES
from app.models.report import Report
from app.repositories.document import DocumentRepository, IngestionJobRepository
from app.repositories.report import ReportRepository
from app.services.base import SessionScopedService
from app.services.readiness import ensure_documents_ready


class ReportService(SessionScopedService):
    def __init__(self, db):
        super().__init__(db)
        self.reports = ReportRepository(db)
        self.docs = DocumentRepository(db)
        self.ingestion_jobs = IngestionJobRepository(db)

    async def submit(self, session_id: UUID, owner_id: UUID) -> Report:
        session = await self._get_open_session(session_id, owner_id)
        company_name = session.company_name
        await ensure_documents_ready(self.docs, self.ingestion_jobs, session_id)
        if await self.reports.active_for_session(session_id):            # cheap early exit
            raise ReportAlreadyRunningError()

        try:
            async with self._transaction():
                await self._get_open_session(session_id, owner_id, for_update=True)   # serialize per session
                if await self.reports.active_for_session(session_id):
                    raise ReportAlreadyRunningError()
                report = await self.reports.create(
                    session_id, company_name, progress={stage: "pending" for stage in STAGES})
        except IntegrityError:                                           # lost a race: the index caught it
            raise ReportAlreadyRunningError()
        return report

    async def get_report(self, session_id: UUID, report_id: UUID, owner_id: UUID) -> Report:
        await self._get_session(session_id, owner_id)
        report = await self.reports.get_for_session(report_id, session_id)
        if report is None:
            raise ReportNotFoundError()
        return report

    async def list_reports(self, session_id: UUID, owner_id: UUID) -> list[Report]:
        await self._get_session(session_id, owner_id)
        return await self.reports.list_for_session(session_id)

    async def get_content(self, session_id: UUID, report_id: UUID, owner_id: UUID) -> Report:
        report = await self.get_report(session_id, report_id, owner_id)
        if not report.content:
            raise ReportNotReadyError()
        return report