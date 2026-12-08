from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class ReportSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    session_id: UUID
    company_name: str
    status: str
    created_at: datetime
    started_at: datetime | None = None
    finished_at: datetime | None = None


class ReportOut(ReportSummary):
    progress: dict[str, str] = {}
    missing_sections: list[str] = []
    error: str | None = None
    content: str | None = None