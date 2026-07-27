from typing import List
from app.documents.ingestion.models import RenderedPage
import requests
from app.documents.visual.models import VisualEmbedding
import numpy as np

class RemoteColQwenEmbedder():
    def __init__(self, url: str, timeout: int = 300):
        self.url = url
        self.embed_url = f"{self.url}/embed"
        self.embed_query_url = f"{self.url}/embed_query"
        self.timeout = timeout

    def embed_batch(self, rendered_pages: List[RenderedPage]):

        files = []
        opened_files = []

        try:

            for page in rendered_pages:

                image_file = open(page.image_path, "rb")
                opened_files.append(image_file)

                files.append(
                    (
                        "files",
                        (
                            page.image_path.name,
                            image_file,
                            "image/png",
                        ),
                    )
                )

            response = requests.post(
                self.embed_url,
                files=files,
                timeout=self.timeout,
            )

            if not response.ok:
                raise RuntimeError(
                    f"Embedding server returned "
                    f"{response.status_code}\n"
                    f"{response.text}"
                )

            payload = response.json()

            embeddings = payload["embeddings"]

            if len(embeddings) != len(rendered_pages):
                raise RuntimeError(
                    "Mismatch between rendered pages and returned embeddings."
                )

            visual_embeddings = []

            for page, embedding in zip(rendered_pages, embeddings):

                visual_embeddings.append(
                    VisualEmbedding(
                        page_number=page.page_number,
                        document_id=page.document_id,
                        document_name=page.document_name,
                        image_path=page.image_path,
                        embeddings=np.asarray(
                            embedding,
                            dtype=np.float32,
                        ),
                    )
                )

            return visual_embeddings

        finally:

            for file in opened_files:
                file.close()

    def embed_query(self, query: str) -> np.ndarray:
        query_request = {
        "query": query
        }

        response = requests.post(
            self.embed_query_url,
            json=query_request,
            timeout=self.timeout,
        )

        if not response.ok:
            raise RuntimeError(
                f"Embedding server returned "
                f"{response.status_code}\n"
                f"{response.text}"
            )

        payload = response.json()

        embedding = np.asarray(
            payload["embedding"],
            dtype=np.float32,
        )

        return embedding


        

 