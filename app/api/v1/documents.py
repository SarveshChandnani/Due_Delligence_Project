from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, File, Response, UploadFile

from app.api.dependencies import CurrentUserId, IngestionServiceDep   # your owner dependency
from app.schemas.document import DocumentOut, IngestionJobOut, UploadResponse
from app.services.ingestion import IngestionService
from app.services.ingestion_runner import run_ingestion_job

router = APIRouter(prefix="/sessions/{session_id}", tags=["documents"])


@router.post("/documents", response_model=UploadResponse, status_code=202)
async def upload_documents(
    session_id: UUID,
    background: BackgroundTasks,
    response: Response,
    owner_id: CurrentUserId,
    service: IngestionServiceDep,
    files: list[UploadFile] = File(...),
):
    result = await service.submit(session_id, owner_id, files)
    if result.job is None:
        response.status_code = 200                    # every file was already ingested
    else:
        background.add_task(run_ingestion_job, result.job.id)
    return UploadResponse(
        job=IngestionJobOut.model_validate(result.job) if result.job else None,
        rejected=result.rejected,
        duplicates=result.duplicates,
    )


@router.get("/ingestion/{job_id}", response_model=IngestionJobOut)
async def get_job(session_id: UUID, job_id: UUID,
                  owner_id: CurrentUserId,
                  service: IngestionServiceDep):
    return await service.get_job(session_id, job_id, owner_id)


@router.get("/documents", response_model=list[DocumentOut])
async def list_documents(session_id: UUID,
                         owner_id: CurrentUserId,
                         service: IngestionServiceDep):
    return await service.list_documents(session_id, owner_id)