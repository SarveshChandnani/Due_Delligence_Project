import os
from pathlib import Path

from qdrant_client import AsyncQdrantClient

_client: AsyncQdrantClient | None = None


def get_async_qdrant_client() -> AsyncQdrantClient:
    """Call from async code only, so the client is created on the running event loop."""
    global _client
    if _client is None:
        url = os.getenv("QDRANT_URL")
        print(url)
        if url:
            _client = AsyncQdrantClient(url=url, api_key=os.getenv("QDRANT_API_KEY"), timeout=30)
        else:

            path = os.getenv("QDRANT_PATH", "qdrant_db")
            Path(path).mkdir(parents=True, exist_ok=True)
            _client = AsyncQdrantClient(path=path)
    return _client


async def close_qdrant_client() -> None:
    global _client
    if _client is not None:
        await _client.close()
        _client = None