from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.auth import get_current_user
from app.core.config import get_settings
from app.core.rate_limit import limiter
from app.db.session import get_db_session
from app.models.user import User
from app.schemas.progress import (
    ActivityHistoryResponse,
    ProgressOverviewResponse,
    StudySessionCreateRequest,
    StudySessionResponse,
)
from app.services.progress_service import ProgressService

settings = get_settings()
router = APIRouter(prefix=f"{settings.api_v1_prefix}/progress", tags=["progress"])


@router.post("/study-sessions", response_model=StudySessionResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("30/minute")
async def create_study_session(
    request: Request,
    payload: StudySessionCreateRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> StudySessionResponse:
    progress_service = ProgressService(session)
    try:
        study_session = await progress_service.create_study_session(
            user_id=current_user.id,
            document_id=payload.document_id,
            chat_session_id=payload.chat_session_id,
            activity_type=payload.activity_type,
            started_at=payload.started_at,
            ended_at=payload.ended_at,
            duration_seconds=payload.duration_seconds,
            metadata_json=payload.metadata,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return StudySessionResponse(
        id=study_session.id,
        document_id=study_session.document_id,
        chat_session_id=study_session.chat_session_id,
        activity_type=study_session.activity_type,
        started_at=study_session.started_at,
        ended_at=study_session.ended_at,
        duration_seconds=study_session.duration_seconds,
        metadata=study_session.metadata_json,
    )


@router.get("/activity-history", response_model=ActivityHistoryResponse)
@limiter.limit("30/minute")
async def get_activity_history(
    request: Request,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> ActivityHistoryResponse:
    progress_service = ProgressService(session)
    items = await progress_service.get_activity_history(user_id=current_user.id)
    return ActivityHistoryResponse(items=items)


@router.get("/overview", response_model=ProgressOverviewResponse)
@limiter.limit("30/minute")
async def get_progress_overview(
    request: Request,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> ProgressOverviewResponse:
    progress_service = ProgressService(session)
    overview = await progress_service.get_overview(user_id=current_user.id)
    return ProgressOverviewResponse(**overview)
