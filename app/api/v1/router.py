from fastapi import APIRouter

from app.api.v1.sessions import router as sessions_router
from app.api.v1.documents import router as document_router
from app.api.v1.reports import router as report_router
from app.api.v1.chat import router as chat_router

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(sessions_router)
api_router.include_router(document_router)
api_router.include_router(report_router)
api_router.include_router(chat_router)