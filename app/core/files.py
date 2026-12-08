import hashlib
import os
from pathlib import Path
from app.core.exceptions import FileTooLarge
import anyio

ALLOWED = {".pdf", ".md", ".markdown", ".xlsx", ".xls"}
MAX_FILES = int(os.getenv("MAX_FILES", "10"))
MAX_FILE_BYTES = int(os.getenv("MAX_FILE_MB", "25")) * 1024 * 1024
MAX_TOTAL_BYTES = int(os.getenv("MAX_TOTAL_MB", "100")) * 1024 * 1024
UPLOAD_ROOT = Path(os.getenv("UPLOAD_DIR", "data/uploads"))





def safe_name(filename: str | None) -> str:
    return Path(filename or "unnamed").name[:200]     


async def save_upload(upload, dest: Path, limit: int) -> tuple[int, str]:
    """Stream to disk in 1 MB pieces, hashing as we go. Returns (size, sha256)."""
    h, size = hashlib.sha256(), 0
    out = await anyio.to_thread.run_sync(dest.open, "wb")
    try:
        while chunk := await upload.read(1 << 20):
            size += len(chunk)
            if size > limit:
                break
            h.update(chunk)
            await anyio.to_thread.run_sync(out.write, chunk)
    finally:
        await anyio.to_thread.run_sync(out.close)
    if size > limit:
        dest.unlink(missing_ok=True)
        raise FileTooLarge(f"file exceeds {limit // (1024 * 1024)} MB")
    return size, h.hexdigest()


def sniff_ok(path: Path) -> bool:
    """Don't trust the extension: check the file's first bytes."""
    ext = path.suffix.lower()
    head = path.read_bytes()[:8]
    if ext == ".pdf":
        return head.startswith(b"%PDF-")
    if ext == ".xlsx":
        return head.startswith(b"PK\x03\x04")
    if ext == ".xls":
        return head.startswith(b"\xd0\xcf\x11\xe0")
    if ext in {".md", ".markdown"}:
        try:
            path.read_bytes()[:4096].decode("utf-8")
            return True
        except UnicodeDecodeError:
            return False
    return False