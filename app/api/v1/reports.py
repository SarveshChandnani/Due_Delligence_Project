from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Response, status

from app.api.dependencies import CurrentUserId, GraphDep, ReportServiceDep
from app.schemas.report import ReportOut, ReportSummary
from app.services.report_runner import run_report_job

router = APIRouter(prefix="/sessions/{session_id}/reports", tags=["Reports"])


@router.post("", response_model=ReportOut, status_code=status.HTTP_202_ACCEPTED)
async def create_report(
    session_id: UUID,
    background: BackgroundTasks,
    owner_id: CurrentUserId,
    service: ReportServiceDep,
    graph: GraphDep,
) -> ReportOut:
    report = await service.submit(session_id, owner_id)
    background.add_task(run_report_job, report.id, graph)
    return ReportOut.model_validate(report)


@router.get("", response_model=list[ReportSummary])
async def list_reports(session_id: UUID, owner_id: CurrentUserId,
                       service: ReportServiceDep) -> list[ReportSummary]:
    reports = await service.list_reports(session_id, owner_id)
    return [ReportSummary.model_validate(r) for r in reports]


@router.get("/{report_id}", response_model=ReportOut)
async def get_report(session_id: UUID, report_id: UUID, owner_id: CurrentUserId,
                     service: ReportServiceDep) -> ReportOut:
    report = await service.get_report(session_id, report_id, owner_id)
    return ReportOut.model_validate(report)


@router.get("/{report_id}/download")
async def download_report(session_id: UUID, report_id: UUID, owner_id: CurrentUserId,
                          service: ReportServiceDep) -> Response:
    report = await service.get_content(session_id, report_id, owner_id)
    return Response(
        content=report.content,
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="due-diligence-{report.id}.md"'},
    )