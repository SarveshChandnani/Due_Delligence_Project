from dataclasses import dataclass
from pathlib import Path
import numpy as np


@dataclass(slots=True)
class VisualEmbedding:
    page_number:int
    document_name:str
    document_id:str
    image_path:str
    embeddings: np.ndarray

    # width: int

    # height: int