import asyncio
import logging
from datetime import datetime, timezone
from uuid import UUID

from langchain_core.messages import HumanMessage

from app.db.session import AsyncSessionLocal
from app.graph.constants import ANALYST_NODES
from app.graph.state import Intent
from app.models.report import ReportStatus
from app.repositories.report import ReportRepository
import os

log = logging.getLogger("dd_graph.report")

REPORT_SLOTS= asyncio.Semaphore(int(os.getenv("REPORT_SLOTS", "2")))       
REPORT_TIMEOUT_S = 15 * 60
MAX_CONCURRENCY = asyncio.Semaphore(int(os.getenv("MAX_CONCURRENCY", "3")))


def _now() -> datetime:
    return datetime.now(timezone.utc)


async def run_report_job(report_id: UUID, graph) -> None:
    async with REPORT_SLOTS:
        await _run(report_id, graph)


async def _run(report_id: UUID, graph) -> None:
    async with AsyncSessionLocal() as db:             # never reuse the request's session here
        repo = ReportRepository(db)
        report = await repo.get(report_id)
        if report is None:
            return
        session_id, company = report.session_id, report.company_name
        progress = dict(report.progress or {})
        try:
            await repo.mark(report_id, ReportStatus.RUNNING, started_at=_now())
            await db.commit()

            values = await asyncio.wait_for(
                _execute(graph, repo, db, report_id, session_id, company, progress),
                timeout=REPORT_TIMEOUT_S)

            graph_status = values.get("report_status")
            text = values.get("final_report")
            missing = list(values.get("missing_sections") or [])

            if graph_status == "failed" or not text:
                await repo.mark(report_id, ReportStatus.FAILED, missing_sections=missing,
                                error=(text or "report generation failed")[:200], finished_at=_now())
            else:
                final = (ReportStatus.COMPLETED if graph_status == "complete"
                         else ReportStatus.COMPLETED_WITH_ERRORS)
                await repo.mark(report_id, final, content=text, missing_sections=missing,
                                finished_at=_now())
            await db.commit()

        except asyncio.TimeoutError:
            log.error("report timed out report=%s", report_id)
            await _fail(db, repo, report_id, "timed out")
        except Exception:
            log.exception("report crashed report=%s", report_id)      # never log report text
            await _fail(db, repo, report_id, "internal error")


async def _execute(graph, repo, db, report_id, session_id, company, progress) -> dict:
    config = {
        "configurable": {"thread_id": f"report:{report_id}"},         # a fresh thread per run
        "max_concurrency": MAX_CONCURRENCY,
    }
    payload = {
        "session_id": str(session_id),
        "company_name": company,
        "intent": Intent.REPORT,
        "messages": [HumanMessage(content=f"Generate a due diligence report for {company}.")],
    }

    async for chunk in graph.astream(payload, config, stream_mode="updates"):
        changed = False
        for node, update in chunk.items():
            update = update if isinstance(update, dict) else {}
            if node == "report_start_node":
                progress.update({n: "running" for n in ANALYST_NODES})
                changed = True
            elif node in ANALYST_NODES:
                failed = node in (update.get("errors") or {})
                progress[node] = "failed" if failed else "done"
                changed = True
            elif node == "synthesizer":
                progress["synthesizer"] = "done"
                changed = True
        if changed:
            await repo.update_progress(report_id, progress)
            await db.commit()                  # commit per update so polling sees live progress

    snapshot = await graph.aget_state(config)
    return snapshot.values


async def _fail(db, repo, report_id, reason: str) -> None:
    try:
        await db.rollback()
        await repo.mark(report_id, ReportStatus.FAILED, error=reason, finished_at=_now())
        await db.commit()
    except Exception:
        log.exception("could not record failure for report=%s", report_id)