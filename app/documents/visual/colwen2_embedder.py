
import torch

from colpali_engine.models import (
    ColQwen2,
    ColQwen2Processor,
)

from transformers.utils.import_utils import (
    is_flash_attn_2_available,
)

from app.documents.ingestion.models import RenderedPage
from app.documents.visual.models import VisualEmbedding
from typing import Iterable

class ColQwen2Embedder:

    def __init__(
        self,
        model_name: str = "vidore/colqwen2-v1.0",
        device: str = "cuda" if torch.cuda.is_available() else "cpu"
    ):

        print("Loading processor...")
        print(model_name)
        self.processor = ColQwen2Processor.from_pretrained(model_name)
        print("Processor loaded.")
        dtype = (
            torch.bfloat16
            if device == "cuda"
            else torch.float32
        )

        print("Loading model...")
        self.model = (
            ColQwen2.from_pretrained(
                model_name,
                torch_dtype=dtype,
                device_map=device
            )
            .eval()
        )
        print(f"model: {self.model}")
        print("Model loaded.")

    def embed(self, rendered_page: RenderedPage) -> VisualEmbedding:

        image = self._load_image(rendered_page)

        batch = self.processor.process_images([image])

        batch = {
            key: value.to(self.model.device)
            for key, value in batch.items()
        }

        with torch.no_grad():
            embeddings = self.model(**batch)

        embeddings = embeddings.cpu().float().numpy()

        return VisualEmbedding(
            page_number=rendered_page.page_number,
            image_path=rendered_page.image_path,
            embeddings=embeddings[0],
        )
    
    def embed_batch(
    self,
    rendered_pages: Iterable[RenderedPage],
) -> list[VisualEmbedding]:

        rendered_pages = list(rendered_pages)

        if not rendered_pages:
            return []

        images = [
            self._load_image(page)
            for page in rendered_pages
        ]

    

        batch = self.processor.process_images(images)

      
        batch = {
            key: value.to(self.model.device)
            for key, value in batch.items()
        }

    
        with torch.no_grad():

            embeddings = self.model(**batch)

        embeddings = embeddings.cpu().float().numpy()

        results = []

        for page, page_embedding in zip(
            rendered_pages,
            embeddings,
        ):

            results.append(

                VisualEmbedding(

                    page_number=page.page_number,

                    image_path=page.image_path,

                    embeddings=page_embedding,

                    width=page.width,

                    height=page.height,

                )

            )

        return results