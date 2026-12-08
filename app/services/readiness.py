from uuid import UUID

import anyio

from app.core.exceptions import DocumentsNotReadyError
from app.core.pipelines import get_text_pipeline
from app.repositories.document import DocumentRepository, IngestionJobRepository
from app.documents.pipelines.parent_pipeline import ParentPipeline


async def ensure_documents_ready(docs: DocumentRepository, jobs: IngestionJobRepository,
                                 session_id: UUID) -> None:
    if await jobs.active_for_session(session_id):
        raise DocumentsNotReadyError("documents are still being processed")
    if await docs.count_ready(session_id) == 0:
        raise DocumentsNotReadyError("no documents have been ingested for this session")

    # Temporary guard. The search index still lives in server memory, so after a restart the
    # database says "ready" while retrieval would find nothing, and the model would answer from air.
    pipeline = get_text_pipeline(str(session_id))
    if not await pipeline.has_documents():
        raise DocumentsNotReadyError("the search index for this session is empty; please re-upload the documents")