from __future__ import annotations

import structlog
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.auth import get_current_user
from app.core.config import get_settings
from app.core.rate_limit import limiter
from app.db.session import get_db_session
from app.models.user import User
from app.schemas.chat import (
    ChatCompletionResponse,
    ChatMessageCreateRequest,
    ChatMessageListResponse,
    ChatMessageResponse,
    ChatSessionCreateRequest,
    ChatSessionResponse,
    SourceChunkResponse,
)
from app.services.chat_service import ChatService
from app.services.document_service import DocumentService
from app.services.rag_service import RAGService

settings = get_settings()
router = APIRouter(prefix=f"{settings.api_v1_prefix}/chat", tags=["chat"])
logger = structlog.get_logger(__name__)


def _message_to_response(message) -> ChatMessageResponse:
    sources_payload = message.metadata_json.get("sources", []) if message.metadata_json else []
    return ChatMessageResponse(
        id=message.id,
        role=message.role,
        content=message.content,
        created_at=message.created_at,
        sources=[SourceChunkResponse(**source) for source in sources_payload],
    )


@router.post("/sessions", response_model=ChatSessionResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("30/minute")
async def create_chat_session(
    request: Request,
    payload: ChatSessionCreateRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> ChatSessionResponse:
    document_service = DocumentService(session)
    document = await document_service.get_by_id(payload.document_id)
    if document is None or document.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    chat_service = ChatService(session)
    chat_session = await chat_service.create_session(
        user_id=current_user.id,
        document_id=document.id,
        title=payload.title or document.title,
    )
    return ChatSessionResponse.model_validate(chat_session)


@router.get("/sessions/{session_id}/messages", response_model=ChatMessageListResponse)
@limiter.limit("60/minute")
async def list_chat_messages(
    request: Request,
    session_id: str,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> ChatMessageListResponse:
    chat_service = ChatService(session)
    chat_session = await chat_service.get_session_for_user(session_id=session_id, user_id=current_user.id)
    if chat_session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat session not found")

    messages = await chat_service.list_messages_for_session(chat_session_id=chat_session.id)
    return ChatMessageListResponse(
        session=ChatSessionResponse.model_validate(chat_session),
        messages=[_message_to_response(message) for message in messages],
    )


@router.post("/sessions/{session_id}/messages", response_model=ChatCompletionResponse)
@limiter.limit("20/minute")
async def send_chat_message(
    request: Request,
    session_id: str,
    payload: ChatMessageCreateRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> ChatCompletionResponse:
    rag_service = RAGService(session)
    try:
        user_message, assistant_message, _ = await rag_service.answer_question(
            chat_session_id=session_id,
            user_id=current_user.id,
            question=payload.content.strip(),
        )
    except ValueError as exc:
        detail = str(exc)
        status_code = (
            status.HTTP_404_NOT_FOUND
            if "not found" in detail.lower()
            else status.HTTP_400_BAD_REQUEST
        )
        raise HTTPException(status_code=status_code, detail=detail) from exc
    except Exception as exc:
        logger.exception(
            "chat.completion_failed",
            session_id=session_id,
            user_id=current_user.id,
            error=str(exc),
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to generate chat response",
        ) from exc

    chat_service = ChatService(session)
    chat_session = await chat_service.get_session_for_user(session_id=session_id, user_id=current_user.id)
    assert chat_session is not None
    return ChatCompletionResponse(
        session=ChatSessionResponse.model_validate(chat_session),
        user_message=_message_to_response(user_message),
        assistant_message=_message_to_response(assistant_message),
    )
