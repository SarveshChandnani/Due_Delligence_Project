from dataclasses import dataclass
from pathlib import Path
from typing import List
from app.documents.retriever.models import VisualSearchResult


@dataclass(slots=True)
class IngestedDocuments:
    session_id: str
    collection_name: str
    total_files: int
    successful: int
    total_chunks: int

@dataclass(slots=True)
class FinalTextContext:
    context:str

@dataclass(slots=True)
class FinalRetrievedContent:
    text_chunk:str
    retrieved_pages: List[VisualSearchResult]


