from app.documents.ingestion.page_renderer import PageRenderer
from app.documents.visual.mock_embedder import MockVisualEmbedder
from app.documents.visual.remote_colqwen2_embedder import RemoteColQwenEmbedder
from app.documents.ingestion.models import RenderedPage
from typing import List
from pathlib import Path
from datetime import datetime
from app.documents.storage.quadrant_indexer import VisualQdrantIndexer
from app.documents.retriever.visual_retriever import VisualRetriever
from app.documents.pipelines.models import IngestedDocuments
from app.documents.retriever.models import VisualSearchResult

class VisualPipeLine:
    def __init__(self,session_id):
        self.renderer = PageRenderer()
        self.embedder = RemoteColQwenEmbedder( url="https://tapeless-defiance-muzzle.ngrok-free.dev")
        self.session_id = session_id
        self.timestamp  = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.output_path  = (
                    Path("app")
                    / "documents"
                    / "storage"
                    / "images"
                    / f"{self.session_id}_{self.timestamp}"
                )
        self.collection_name = f"{session_id}_visual".lower().replace(" ", "_")
        self.qdrant_indexer = VisualQdrantIndexer(self.collection_name)
        self.visualRetriever = VisualRetriever(self.collection_name,self.embedder,self.qdrant_indexer)
        self.total_files_processed = 0
        self.total_rendered_pages=0
        
    
    def ingest(self, file_paths: List[str]):
        for file_path in file_paths:

            file_path = Path(file_path)

            if file_path.suffix.lower() != ".pdf":
                continue
            self.total_files_processed += 1
            rendered_pages = list(
                self.renderer.render(file_path, self.output_path)
            )

            if not rendered_pages:
                continue
            self.total_rendered_pages += len(rendered_pages)

            embeddings = self.embedder.embed_batch(rendered_pages)

            self.qdrant_indexer.index(embeddings)
        return IngestedDocuments(
            session_id=self.session_id,
            collection_name=self.collection_name,
            total_files=self.total_files_processed,
            successful=self.total_files_processed,
            total_chunks=self.total_rendered_pages
        )

    def retrieve(self,query:str,pages_to_retrieve: int = 2)-> List[VisualSearchResult]:
        result = self.visualRetriever.retrieve(query,pages_to_retrieve)
        return result
        


                
        


            

                

        

