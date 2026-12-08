from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.chat import ChatMessage


class ChatRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def add(self, session_id: UUID, role: str, content: str) -> ChatMessage:
        message = ChatMessage(session_id=session_id, role=role, content=content)
        self.db.add(message)
        await self.db.flush()
        return message

    async def list_recent(self, session_id: UUID, limit: int) -> list[ChatMessage]:
        rows = await self.db.scalars(
            select(ChatMessage).where(ChatMessage.session_id == session_id)
            .order_by(ChatMessage.created_at.desc()).limit(limit))
        return list(reversed(list(rows)))                            # oldest first