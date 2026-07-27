from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True)
class RenderedPage:
    document_id: str
    document_name: str
    page_number: int
    image_path: Path
