from pathlib import Path
from typing import Generator
import fitz

from app.documents.ingestion.models import RenderedPage
from datetime import datetime

class PageRenderer:
     def __init__(
        self,
        dpi: int = 300,
        image_format: str = "png",
    ):
        self.dpi = dpi
        self.image_format = image_format

     def render(
        self,
        pdf_path: str | Path,
        output_dir: str | Path,
    ) -> Generator[RenderedPage, None, None]:
        timestamp  = datetime.now().strftime("%Y%m%d_%H%M%S")
        pdf_path = Path(pdf_path)
        document_name = pdf_path.name
        document_id = pdf_path.stem
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        document = fitz.open(pdf_path)

        zoom = self.dpi / 72
        matrix = fitz.Matrix(zoom, zoom)

        try:

            for page_index in range(document.page_count):

                page = document.load_page(page_index)

                pixmap = page.get_pixmap(
                    matrix=matrix,
                    alpha=False,
                )

                image_path = (
                    output_dir
                    / f"page_{timestamp}_{page_index + 1}.{self.image_format}"
                )

                pixmap.save(image_path)

                yield RenderedPage(
                    page_number= page_index + 1,
                    image_path=image_path,
                    document_name = document_name,
                    document_id= document_id
                )

        finally:
            document.close()