from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, ConfigDict


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    name: str
    status: str
    error: str | None = None
    pages: int | None = None
    size_bytes: int
    created_at: datetime


class IngestionJobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    session_id: UUID
    status: str
    error: str | None = None
    created_at: datetime
    started_at: datetime | None = None
    finished_at: datetime | None = None
    documents: list[DocumentOut] = []


class RejectedFile(BaseModel):
    name: str
    reason: str


class UploadResponse(BaseModel):
    job: IngestionJobOut | None = None     # None when every file was already ingested
    rejected: list[RejectedFile] = []
    duplicates: list[str] = []