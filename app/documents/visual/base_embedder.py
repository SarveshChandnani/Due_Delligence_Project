from abc import ABC, abstractmethod

from app.documents.ingestion.models import RenderedPage
from app.documents.visual.models import VisualEmbedding


class BaseVisualEmbedder(ABC):

    @abstractmethod
    def embed_batch(
        self,
        pages: list[RenderedPage],
    ) -> list[VisualEmbedding]:
        ...