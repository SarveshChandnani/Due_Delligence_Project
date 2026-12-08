import uuid
from dataclasses import dataclass, field
from pathlib import Path
from uuid import UUID

import anyio
from fastapi import UploadFile
from sqlalchemy.exc import IntegrityError

from app.core.exceptions import (DocumentsNotReadyError, IngestionJobAlreadyRunningError,
                                 IngestionJobNotFoundError, NoFilesProvidedError,
                                 NoValidFilesError, SessionArchivedError, SessionNotFoundError,
                                 TooManyFilesError)
from app.core.files import (ALLOWED, MAX_FILE_BYTES, MAX_FILES, MAX_TOTAL_BYTES, UPLOAD_ROOT,
                            FileTooLarge, safe_name, save_upload, sniff_ok)
from app.models.document import DocStatus, Document, IngestionJob
from app.repositories.document import DocumentRepository, IngestionJobRepository
from app.repositories.session import SessionRepository
from app.schemas.document import RejectedFile
from app.services.base import TransactionalService


@dataclass
class _Saved:
    name: str
    ext: str
    sha256: str
    size: int
    path: Path


@dataclass
class SubmitResult:
    job: IngestionJob | None
    rejected: list[RejectedFile] = field(default_factory=list)
    duplicates: list[str] = field(default_factory=list)


async def _invalid_reason(path: Path, size: int, total: int) -> str | None:
    if total > MAX_TOTAL_BYTES:
        return "request too large"
    if size == 0:
        return "empty file"
    if not await anyio.to_thread.run_sync(sniff_ok, path):
        return "content does not match file type"
    return None


class IngestionService(TransactionalService):
    def __init__(self, db):
        super().__init__(db)
        self.sessions = SessionRepository(db)
        self.docs = DocumentRepository(db)
        self.jobs = IngestionJobRepository(db)

    # ---- helpers -------------------------------------------------------------
    async def _get_session(self, session_id: UUID, owner_id: UUID, for_update: bool = False):
        session = await self.sessions.get_by_id(
            session_id=session_id, owner_id=owner_id, for_update=for_update)
        if session is None:
            raise SessionNotFoundError()
        return session

    async def _get_open_session(self, session_id: UUID, owner_id: UUID, for_update: bool = False):
        session = await self._get_session(session_id, owner_id, for_update)
        if session.archived_at is not None:                 # product decision: no uploads to archived
            raise SessionArchivedError()
        return session

    # ---- upload --------------------------------------------------------------
    async def submit(self, session_id: UUID, owner_id: UUID,
                     uploads: list[UploadFile]) -> SubmitResult:
        if not uploads:
            raise NoFilesProvidedError()
        if len(uploads) > MAX_FILES:
            raise TooManyFilesError(MAX_FILES)

        await self._get_open_session(session_id, owner_id)
        if await self.jobs.active_for_session(session_id):          # cheap early exit
            raise IngestionJobAlreadyRunningError()

        folder = UPLOAD_ROOT / str(session_id)
        folder.mkdir(parents=True, exist_ok=True)

        written: list[Path] = []                  # everything we wrote, for cleanup on failure
        rejected: list[RejectedFile] = []
        candidates: list[_Saved] = []
        committed = False
        try:
            total = 0
            for up in uploads:
                name = safe_name(up.filename)
                ext = Path(name).suffix.lower()
                if ext not in ALLOWED:
                    rejected.append(RejectedFile(name=name, reason=f"unsupported type {ext or '(none)'}"))
                    continue
                dest = folder / f"{uuid.uuid4().hex}{ext}"        
                written.append(dest)
                try:
                    size, sha = await save_upload(up, dest, MAX_FILE_BYTES)
                except FileTooLarge as e:
                    rejected.append(RejectedFile(name=name, reason=str(e)))
                    continue
                total += size
                reason = await _invalid_reason(dest, size, total)
                if reason:
                    dest.unlink(missing_ok=True)
                    rejected.append(RejectedFile(name=name, reason=reason))
                    continue
                candidates.append(_Saved(name, ext, sha, size, dest))

            existing = await self.docs.find_by_hashes(session_id, {c.sha256 for c in candidates})
            fresh: list[_Saved] = []
            replace: list[Document] = []
            duplicates: list[str] = []
            seen: set[str] = set()
            for c in candidates:
                old = existing.get(c.sha256)
                if c.sha256 in seen or (old and old.status != DocStatus.FAILED):
                    c.path.unlink(missing_ok=True)                   # already ingested or repeated here
                    duplicates.append(c.name)
                    continue
                seen.add(c.sha256)
                if old:                                              # an earlier attempt failed: retry
                    replace.append(old)
                fresh.append(c)

            if not fresh:
                if duplicates:
                    return SubmitResult(job=None, rejected=rejected, duplicates=duplicates)
                raise NoValidFilesError(rejected)

            old_paths = [Path(o.storage_path) for o in replace]      # read before the rows are deleted
            try:
                async with self._transaction():
                    await self._get_open_session(session_id, owner_id, for_update=True)  # serialize per session
                    if await self.jobs.active_for_session(session_id):
                        raise IngestionJobAlreadyRunningError()
                    for old in replace:
                        await self.docs.delete(old)
                    job = await self.jobs.create(session_id)
                    await self.docs.add_many([
                        Document(session_id=session_id, job_id=job.id, name=c.name, ext=c.ext,
                                 sha256=c.sha256, size_bytes=c.size, storage_path=str(c.path))
                        for c in fresh])
                    job_id = job.id
            except IntegrityError:                                    # lost a race: DB constraint caught it
                raise IngestionJobAlreadyRunningError()
            committed = True
        except BaseException:
            if not committed:
                for p in written:
                    p.unlink(missing_ok=True)
            raise

        for p in old_paths:
            p.unlink(missing_ok=True)
        job = await self.jobs.get_with_documents(job_id)             # fresh, relationships loaded
        return SubmitResult(job=job, rejected=rejected, duplicates=duplicates)

    # ---- reads ---------------------------------------------------------------
    async def get_job(self, session_id: UUID, job_id: UUID, owner_id: UUID) -> IngestionJob:
        await self._get_session(session_id, owner_id)                 # archived sessions stay readable
        job = await self.jobs.get_with_documents(job_id)
        if job is None or job.session_id != session_id:               # never reveal other sessions' jobs
            raise IngestionJobNotFoundError()
        return job

    async def list_documents(self, session_id: UUID, owner_id: UUID) -> list[Document]:
        await self._get_session(session_id, owner_id)
        return await self.docs.list_for_session(session_id)

    async def ensure_ready(self, session_id: UUID, owner_id: UUID) -> None:
        """Call before /ask and /report."""
        await self._get_session(session_id, owner_id)
        if await self.jobs.active_for_session(session_id):
            raise DocumentsNotReadyError("documents are still being processed")
        if await self.docs.count_ready(session_id) == 0:
            raise DocumentsNotReadyError("no documents have been ingested for this session")