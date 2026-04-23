from __future__ import annotations

from dataclasses import asdict

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.auth import get_current_user
from app.core.config import get_settings
from app.core.rate_limit import limiter
from app.db.session import get_db_session
from app.models.user import User
from app.schemas.feature_common import SourceReference
from app.schemas.summary import SummaryGenerateRequest, SummaryListResponse, SummaryResponse
from app.services.feature_generation_service import FeatureGenerationService
from app.services.progress_service import ProgressService
from app.services.summary_service import SummaryService

settings = get_settings()
router = APIRouter(prefix=f"{settings.api_v1_prefix}/summaries", tags=["summaries"])
logger = structlog.get_logger(__name__)


def _summary_to_response(summary) -> SummaryResponse:
    sources = summary.metadata_json.get("sources", []) if summary.metadata_json else []
    return SummaryResponse(
        id=summary.id,
        document_id=summary.document_id,
        title=summary.title,
        format=summary.format,
        content=summary.content,
        version=summary.version,
        created_at=summary.created_at,
        sources=[SourceReference(**source) for source in sources],
    )


@router.post("/generate", response_model=SummaryResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("10/minute")
async def generate_summary(
    request: Request,
    payload: SummaryGenerateRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> SummaryResponse:
    generation_service = FeatureGenerationService(session)
    try:
        generated, sources = await generation_service.generate_summary(
            user_id=current_user.id,
            document_id=payload.document_id,
            format_value=payload.format,
            title=payload.title,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("summary.generate_failed", user_id=current_user.id, error=str(exc))
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to generate summary",
        ) from exc

    summary_service = SummaryService(session)
    summary = await summary_service.create_summary(
        user_id=current_user.id,
        document_id=payload.document_id,
        title=payload.title or generated.title,
        format_value=payload.format,
        content=generated.content,
        metadata_json={"sources": [asdict(source) for source in sources]},
    )
    progress_service = ProgressService(session)
    try:
        await progress_service.record_summary_activity(
            user_id=current_user.id,
            summary_id=summary.id,
            document_id=summary.document_id,
        )
    except Exception as exc:
        logger.exception("summary.progress_log_failed", summary_id=summary.id, error=str(exc))
    return _summary_to_response(summary)


@router.get("", response_model=SummaryListResponse)
@limiter.limit("30/minute")
async def list_summaries(
    request: Request,
    document_id: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> SummaryListResponse:
    summary_service = SummaryService(session)
    summaries = await summary_service.list_summaries_for_user(
        user_id=current_user.id,
        document_id=document_id,
    )
    return SummaryListResponse(summaries=[_summary_to_response(summary) for summary in summaries])


@router.get("/{summary_id}", response_model=SummaryResponse)
@limiter.limit("60/minute")
async def get_summary(
    request: Request,
    summary_id: str,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> SummaryResponse:
    summary_service = SummaryService(session)
    summary = await summary_service.get_summary_for_user(summary_id=summary_id, user_id=current_user.id)
    if summary is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Summary not found")
    return _summary_to_response(summary)
