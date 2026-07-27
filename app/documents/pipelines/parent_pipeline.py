from app.documents.pipelines.text_pipeline import TextPipeline
from app.documents.pipelines.visual_pipeline import VisualPipeLine
from typing import List
from app.documents.retriever.models import VisualSearchResult
from app.documents.pipelines.models import FinalRetrievedContent
from pathlib import Path
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
import base64
class ParentPipeline:
    def __init__(self,session_id):
        self.session_id = session_id
        self.text_pipeline = TextPipeline(self.session_id)
        self.visual_pipeline = VisualPipeLine(self.session_id)

    def ingest(self, file_paths: List[str]):
        self.text_pipeline.ingest(file_paths)
        self.visual_pipeline.ingest(file_paths)

    def retrive(self,query: str,chunks_to_retrieve: int =5, pages_to_retrieve: int = 2):
        text_chunk = self.text_pipeline.hybrid_search(query,chunks_to_retrieve)
        retrieved_pages = self.visual_pipeline.retrieve(query,pages_to_retrieve)
        return FinalRetrievedContent(
           text_chunk= text_chunk.context,
           retrieved_pages=retrieved_pages
        )
      
    def ask(self,query:str):
        retrieved_content = self.retrive(query)
        text_chunk: str = retrieved_content.text_chunk
        retrieved_pages: List[VisualSearchResult] = retrieved_content.retrieved_pages
        content = [
                {
                    "type": "text",
                    "text": f"""You are a due diligence expert. Answer the user's question using the provided text excerpts and the images of the document pages.
                    User Question: {query}
                    Relevant Text Chunks:
                    {text_chunk}
        The following images are the most relevant pages from the documents. Use both the text and the visual information in the images to give a precise and complete answer.
        """
                }
        ]
        print(f"content_before_pages: {content}")
        for page in retrieved_pages:
            base64_image = self.encode_image(page.image_path)

            content.append({
                "type": "text",
                "text": f"\n--- Page {page.page_number} from {page.document_name} (score: {page.score:.3f}) ---"
            })
            content.append({
                "type": "image_url",
                "image_url": {
                    "url": f"data:image/png;base64,{base64_image}",
                    "detail": "high"
                }
            })
        llm = ChatOpenAI(
                model="gpt-4o",
                temperature=0.2,
                max_tokens=1500,
            )
        # print(f"final_content: {content}")

 
        messages = [
            SystemMessage(content="You are a highly accurate due diligence analyst. Always ground your answers in the provided text and images. If the information is not present, say so clearly."),
            HumanMessage(content=content)
        ]

        response = llm.invoke(messages)
        return response.content


    def encode_image(self,image_path: Path) -> str:
        """Convert image to base64 string for GPT-4o"""
        with open(image_path, "rb") as image_file:
            return base64.b64encode(image_file.read()).decode("utf-8")
        
        



    

    
    
        