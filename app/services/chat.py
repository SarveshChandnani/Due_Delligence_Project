import asyncio
import logging
from uuid import UUID

from langchain_core.messages import HumanMessage

from app.core.exceptions import ChatBusyError, ChatFailedError, ChatTimeoutError
from app.core.locks import chat_locks
from app.graph.state import Intent
from app.models.chat import ChatMessage
from app.repositories.chat import ChatRepository
from app.repositories.document import DocumentRepository, IngestionJobRepository
from app.services.base import SessionScopedService
from app.services.readiness import ensure_documents_ready

log = logging.getLogger("dd_graph.chat")
CHAT_TIMEOUT_S = 90


class ChatService(SessionScopedService):
    def __init__(self, db, graph):
        super().__init__(db)
        self.graph = graph
        self.messages = ChatRepository(db)
        self.docs = DocumentRepository(db)
        self.ingestion_jobs = IngestionJobRepository(db)

    async def send_message(self, session_id: UUID, owner_id: UUID,
                           content: str) -> tuple[ChatMessage, ChatMessage]:
        session = await self._get_open_session(session_id, owner_id)
        company_name = session.company_name
        await ensure_documents_ready(self.docs, self.ingestion_jobs, session_id)

        lock = chat_locks.get(str(session_id))
        if lock.locked():                         # no await between this check and acquiring
            raise ChatBusyError()
        async with lock:
            async with self._transaction():       # commits, which also ends the read transaction above
                user_message = await self.messages.add(session_id, "user", content)

            answer = await self._ask(session_id, company_name, content)   # no DB transaction open here

            async with self._transaction():
                assistant_message = await self.messages.add(session_id, "assistant", answer)

        return user_message, assistant_message

    async def list_messages(self, session_id: UUID, owner_id: UUID, limit: int) -> list[ChatMessage]:
        await self._get_session(session_id, owner_id)          # archived sessions stay readable
        return await self.messages.list_recent(session_id, limit)

    async def _ask(self, session_id: UUID, company_name: str, content: str) -> str:
        config = {"configurable": {"thread_id": f"chat:{session_id}"}}
        payload = {
            "session_id": str(session_id),
            "company_name": company_name,
            "intent": Intent.RAG,
            "messages": [HumanMessage(content=content)],
        }
        try:
            result = await asyncio.wait_for(self.graph.ainvoke(payload, config), timeout=CHAT_TIMEOUT_S)
        except asyncio.TimeoutError:
            raise ChatTimeoutError()
        except Exception:
            log.exception("chat graph failed session=%s", session_id)    # never log message text
            raise ChatFailedError()

        messages = result.get("messages") or []
        answer = (messages[-1].content or "").strip() if messages else ""
        if not answer:
            raise ChatFailedError()
        return answer