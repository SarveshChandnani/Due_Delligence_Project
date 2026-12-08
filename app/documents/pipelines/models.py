from dataclasses import dataclass
from pathlib import Path
from typing import List
from app.documents.retriever.models import VisualSearchResult
from pydantic import BaseModel, Field

@dataclass(slots=True)
class IngestedDocuments:
    session_id: str
    collection_name: str
    total_files: int
    successful: int
    total_chunks: int



@dataclass(slots=True)
class FinalRetrievedContent:
    text_chunk:str
    retrieved_pages: List[VisualSearchResult]

class RetrievedChunk(BaseModel):
    text: str
    source: str
    page: int | None = None
    sheet: str | None = None
    score: float | None = None


class FinalTextContext(BaseModel):
    context: str
    chunks: list[RetrievedChunk] = Field(default_factory=list)

    @property
    def is_empty(self) -> bool:
        return not self.context.strip()


