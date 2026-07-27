from typing import List

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    MultiVectorComparator,
    MultiVectorConfig,
    PointStruct,
    VectorParams,
)

from app.documents.visual.models import VisualEmbedding
from pathlib import Path
import uuid
import numpy as np




class VisualQdrantIndexer:

    def __init__(
        self,
        collection_name: str,
        host: str = "localhost",
        port: int = 6333,
    ):
        self.collection_name = collection_name

        storage_path = (
            Path("app")
            / "documents"
            / "storage"
            / "qdrant"
        )

        storage_path.mkdir(parents=True, exist_ok=True)

        self.client = QdrantClient(
            path=str(storage_path)
        )

        self._create_collection()

    def _create_collection(self):
        """
        Creates the visual collection if it does not already exist.
        """

        existing_collections = {
            collection.name
            for collection in self.client.get_collections().collections
        }

        if self.collection_name in existing_collections:
            print(f"Collection '{self.collection_name}' already exists.")
            return

        self.client.create_collection(
            collection_name=self.collection_name,
            vectors_config=VectorParams(
                size=128,
                distance=Distance.COSINE,
                multivector_config=MultiVectorConfig(
                    comparator=MultiVectorComparator.MAX_SIM
                ),
            ),
        )

        print(f"Created collection '{self.collection_name}'.")

    def index(
        self,
        visual_embeddings: List[VisualEmbedding],
    ):
        """
        Stores ColQwen2/ColPali multivectors in Qdrant.
        """

        points = []

        for embedding in visual_embeddings:
            point_id = str(uuid.uuid4())

            points.append(
                PointStruct(
                    id=point_id,


                    vector=embedding.embeddings.tolist(),

                    payload={
                        "document_id": embedding.document_id,
                        "document_name": embedding.document_name,
                        "page_number": embedding.page_number,
                        "image_path": str(embedding.image_path),
                    },
                )
            )

        self.client.upsert(
            collection_name=self.collection_name,
            points=points,
            wait=True,
        )

        print(f"Indexed {len(points)} visual pages.")

    def retrieve(self,embeddings: np.ndarray,pages_to_retrieve: int = 2):
        search_result = self.client.query_points(
            collection_name=self.collection_name,
            query=embeddings,                          
            limit=pages_to_retrieve,
            with_payload=True,
            with_vectors=False,
        )
        return search_result