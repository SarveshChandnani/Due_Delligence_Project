import numpy as np

from app.documents.ingestion.models import RenderedPage
from app.documents.visual.models import VisualEmbedding

from .base_embedder import BaseVisualEmbedder


class MockVisualEmbedder(BaseVisualEmbedder):

    def embed_batch(
        self,
        pages: list[RenderedPage],
    ) -> list[VisualEmbedding]:

        embeddings = []

        for page in pages:

            embeddings.append(

                VisualEmbedding(

                    page_number=page.page_id,

                    image_path=page.image_path,

                    width=page.width,

                    height=page.height,

                    embeddings=np.random.rand(620, 128),

                )

            )

        return embeddings