import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime, ForeignKey, Index, String, Text, Uuid, text
from sqlalchemy.orm import Mapped, mapped_column


from app.db.base import Base


def _now() -> datetime:
    return datetime.now(timezone.utc)


class ReportStatus:
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    COMPLETED_WITH_ERRORS = "completed_with_errors"
    FAILED = "failed"
    ACTIVE = (QUEUED, RUNNING)


class Report(Base):
    __tablename__ = "reports"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("sessions.id", ondelete="CASCADE"), index=True)
    company_name: Mapped[str] = mapped_column(String(255))            # snapshot at request time
    status: Mapped[str] = mapped_column(String(32), default=ReportStatus.QUEUED)
    progress: Mapped[dict] = mapped_column(JSON, default=dict)        # {"team_analyst": "done", ...}
    missing_sections: Mapped[list] = mapped_column(JSON, default=list)
    content: Mapped[str | None] = mapped_column(Text, nullable=True)
    error: Mapped[str | None] = mapped_column(String(200), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        # One active report per session, guaranteed by the database even under a race.
        Index("uq_one_active_report_per_session", "session_id", unique=True,
              postgresql_where=text("status IN ('queued','running')")),
    )