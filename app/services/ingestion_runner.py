import logging
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

import anyio

from app.core.pipelines import get_text_pipeline
from app.db.session import AsyncSessionLocal
from app.models.document import DocStatus, JobStatus
from app.repositories.document import DocumentRepository, IngestionJobRepository

log = logging.getLogger("dd_graph.ingest")

INGEST_LIMITER = anyio.CapacityLimiter(2)       # at most 2 heavy ingestion threads per process


def _now() -> datetime:
    return datetime.now(timezone.utc)


async def run_ingestion_job(job_id: UUID) -> None:
    async with AsyncSessionLocal() as db:
        jobs, docs = IngestionJobRepository(db), DocumentRepository(db)
        job = await jobs.get_with_documents(job_id)
        if job is None:
            return
        items = [(d.id, d.name, d.storage_path) for d in job.documents]   # plain values, not ORM objects
        session_id = job.session_id
        try:
            await jobs.mark(job_id, JobStatus.PROCESSING, started_at=_now())
            await db.commit()

            pipeline = get_text_pipeline(str(session_id))

            for doc_id, name, path in items:
                await docs.update(doc_id, status=DocStatus.PROCESSING)
                await db.commit()
                res = await pipeline.ingest_file(Path(path), name)
                Path(path).unlink(missing_ok=True) 
                # res = await anyio.to_thread.run_sync(
                #     pipeline.ingest_file, Path(path), name, limiter=INGEST_LIMITER)
                ok = res["status"] in ("ready", "duplicate")          # "duplicate" = already indexed
                await docs.update(doc_id,
                                  status=DocStatus.READY if ok else DocStatus.FAILED,
                                  error=None if ok else res.get("error"),
                                  pages=res.get("pages"))
                await db.commit()                                     # per file, so polling sees progress

            # await anyio.to_thread.run_sync(pipeline.finalize, limiter=INGEST_LIMITER)

            statuses = await docs.statuses_for_job(job_id)
            failed = statuses.count(DocStatus.FAILED)
            final = (JobStatus.FAILED if failed == len(statuses)
                     else JobStatus.COMPLETED_WITH_ERRORS if failed else JobStatus.COMPLETED)
            await jobs.mark(job_id, final, finished_at=_now())
            await db.commit()
        except Exception:
            log.exception("ingestion job crashed job=%s", job_id)     # never log document text
            try:
                await db.rollback()
                await docs.fail_unfinished(job_id, "internal error")
                await jobs.mark(job_id, JobStatus.FAILED, error="internal error", finished_at=_now())
                await db.commit()
            except Exception:
                log.exception("could not record failure for job=%s", job_id)