from app.documents.visual.remote_colqwen2_embedder import RemoteColQwenEmbedder
from app.documents.storage.quadrant_indexer import VisualQdrantIndexer
from app.documents.retriever.models import VisualSearchResult
from typing import List

class VisualRetriever:
    def __init__(self,collection_name:str,embedder:RemoteColQwenEmbedder,qdrantIndexer: VisualQdrantIndexer):
        self.collection_name = collection_name
        self.embedder = embedder
        self.qdrantIndexer = qdrantIndexer
    

    def retrieve(self,query: str,pages_to_retrieve:int = 2)-> List[VisualSearchResult]:
        query_embeddings = self.embedder.embed_query(query)
        search_result = self.qdrantIndexer.retrieve(query_embeddings,pages_to_retrieve)
        print(f"search_result: {len(search_result.points)}")
        search_results = []
        for point in search_result.points:
            result = VisualSearchResult(
                score = point.score,
                document_id=point.payload['document_id'],
                document_name=point.payload['document_name'],
                page_number=point.payload['page_number'],
                image_path=point.payload['image_path']
            )
            search_results.append(result)
        return search_results
        
        
        

