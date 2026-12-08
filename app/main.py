from contextlib import asynccontextmanager
import logging

from fastapi import Depends, FastAPI, HTTPException, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.logging import configure_logging
from app.db.dependencies import get_db
from app.db.session import engine
from sqlalchemy.engine import make_url
from pathlib import Path

from app.core.config import settings
from app.api.v1.router import api_router
from app.db.base import Base
from app.core.exception_handlers import register_exception_handlers
from app.repositories.document import IngestionJobRepository
from app.repositories.report import ReportRepository
from app.db.session import AsyncSessionLocal
from app.graph.graph import create_due_diligence_graph
from app.core.pipelines import get_processor
from langgraph.checkpoint.memory import MemorySaver
from app.core.qdrant import close_qdrant_client
from app.core.gate import ApiKeyGate
import os

from dotenv import load_dotenv
load_dotenv()


logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging(settings.LOG_LEVEL)

    logger.info("Starting application: %s", settings.APP_NAME)

    if settings.APP_ENV == "development":
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as db:
        jobs = await IngestionJobRepository(db).fail_stuck()
        reports = await ReportRepository(db).fail_stuck()
        await db.commit()
        if jobs or reports:
            logger.warning("marked %d ingestion job(s) and %d report(s) as interrupted", jobs, reports)

        app.state.graph = create_due_diligence_graph(get_processor, checkpointer=MemorySaver())

    try:
        yield
        await close_qdrant_client()
    finally:
        await engine.dispose()
        logger.info("Database engine disposed")


app = FastAPI(
    title=settings.APP_NAME,
    debug=settings.DEBUG,
    lifespan=lifespan,
)

app.include_router(api_router)
register_exception_handlers(app)

if os.getenv("ENV") =="PROD" and not os.getenv("GATE_KEY"):
    raise RuntimeError("GATE_KEY must be set in production")    
if key := os.getenv("GATE_KEY"):
    app.add_middleware(ApiKeyGate, key=key)

@app.get("/health", include_in_schema=False)
async def health():
    return {"status": "ok"}

@app.get("/health/live", tags=["Health"])
async def liveness_check():
    """
    Confirms that the API process is running.
    """

    return {
        "status": "alive",
    }


@app.get("/health/ready", tags=["Health"])
async def readiness_check(
    db: AsyncSession = Depends(get_db),
):
    """
    Confirms that the API can communicate with PostgreSQL.
    """

    try:
        await db.execute(text("SELECT 1"))

        return {
            "status": "ready",
            "database": "connected",
        }

    except SQLAlchemyError:
        logger.exception("Database readiness check failed")

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database is currently unavailable",
        )