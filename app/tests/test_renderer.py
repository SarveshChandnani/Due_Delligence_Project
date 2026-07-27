from pathlib import Path

from app.documents.ingestion.page_renderer import PageRenderer


renderer = PageRenderer(dpi=300)

pdf_path = Path("app/tests/test_document/zepto.pdf")

output_dir = ( Path("app")
                    / "documents"
                    / "storage"
                    / "images"
)

for page in renderer.render(
    pdf_path=pdf_path,
    output_dir=output_dir,
):
    print(page)