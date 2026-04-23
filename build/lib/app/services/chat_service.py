from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.chat_message import ChatMessage, ChatMessageRole
from app.models.chat_session import ChatSession


class ChatService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_session(
        self,
        *,
        user_id: str,
        document_id: str,
        title: str | None,
    ) -> ChatSession:
        chat_session = ChatSession(
            user_id=user_id,
            document_id=document_id,
            title=title,
        )
        self.session.add(chat_session)
        await self.session.commit()
        await self.session.refresh(chat_session)
        return chat_session

    async def get_session_for_user(
        self,
        *,
        session_id: str,
        user_id: str,
    ) -> ChatSession | None:
        result = await self.session.execute(
            select(ChatSession).where(
                ChatSession.id == session_id,
                ChatSession.user_id == user_id,
            ),
        )
        return result.scalar_one_or_none()

    async def create_message(
        self,
        *,
        chat_session_id: str,
        role: ChatMessageRole,
        content: str,
        user_id: str | None = None,
        metadata_json: dict | None = None,
    ) -> ChatMessage:
        message = ChatMessage(
            chat_session_id=chat_session_id,
            user_id=user_id,
            role=role,
            content=content,
            metadata_json=metadata_json or {},
        )
        self.session.add(message)
        return message

    async def list_messages_for_session(
        self,
        *,
        chat_session_id: str,
        limit: int | None = None,
    ) -> list[ChatMessage]:
        statement = (
            select(ChatMessage)
            .where(ChatMessage.chat_session_id == chat_session_id)
            .order_by(ChatMessage.created_at.asc())
        )
        if limit is not None:
            statement = statement.limit(limit)

        result = await self.session.execute(statement)
        return list(result.scalars().all())

    async def list_recent_messages_for_session(
        self,
        *,
        chat_session_id: str,
        limit: int,
    ) -> list[ChatMessage]:
        result = await self.session.execute(
            select(ChatMessage)
            .where(ChatMessage.chat_session_id == chat_session_id)
            .order_by(ChatMessage.created_at.desc())
            .limit(limit),
        )
        return list(reversed(result.scalars().all()))

    async def touch_session(self, chat_session: ChatSession) -> None:
        # ✅ FIXED: removed UTC timezone to match DB (TIMESTAMP WITHOUT TIME ZONE)
        chat_session.last_message_at = datetime.now()
        await self.session.flush()