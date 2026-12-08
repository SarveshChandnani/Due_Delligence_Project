import threading
from app.documents.pipelines.parent_pipeline import ParentPipeline, TextPipeline

_pipelines: dict[str, ParentPipeline] = {}
_lock = threading.Lock()

def get_processor(session_id: str) -> ParentPipeline:
    with _lock:
        p = _pipelines.get(session_id)
        if p is None:
            p = ParentPipeline(session_id, enable_visual=False)
            _pipelines[session_id] = p
        return p

def get_text_pipeline(session_id: str) ->TextPipeline: 
    return get_processor(session_id).text_pipeline

def evict(session_id: str) -> None:           # call this when a session is deleted
    with _lock:
        _pipelines.pop(session_id, None)