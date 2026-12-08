
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


# Incoming request when creating a session
class SessionCreate(BaseModel):
    company_name: str = Field(
        min_length=1,
        max_length=255,
    )


# Response returned after creating or retrieving a session
class SessionResponse(BaseModel):
    id: UUID
    company_name: str
    created_at: datetime
    updated_at: datetime
    archived_at: datetime | None
    deleted_at: datetime | None

    model_config = ConfigDict(from_attributes=True)
