from __future__ import annotations

from dataclasses import asdict

import structlog
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.auth import get_current_user
from app.core.config import get_settings
from app.core.rate_limit import limiter
from app.db.session import get_db_session
from app.models.user import User
from app.schemas.feature_common import SourceReference
from app.schemas.quiz import (
    QuizAttemptCreateRequest,
    QuizAttemptListResponse,
    QuizAttemptResponse,
    QuizGenerateRequest,
    QuizGenerateResponse,
    QuizListResponse,
    QuizResponse,
)
from app.services.feature_generation_service import FeatureGenerationService
from app.services.progress_service import ProgressService
from app.services.quiz_service import QuizService

settings = get_settings()
router = APIRouter(prefix=f"{settings.api_v1_prefix}/quizzes", tags=["quizzes"])
logger = structlog.get_logger(__name__)


def _quiz_to_response(quiz) -> QuizResponse:
    return QuizResponse(
        id=quiz.id,
        document_id=quiz.document_id,
        title=quiz.title,
        quiz_type=quiz.quiz_type,
        difficulty=quiz.difficulty,
        question_count=quiz.question_count,
        status=quiz.status,
        questions=quiz.questions_json,
        created_at=quiz.created_at,
    )


def _attempt_to_response(attempt) -> QuizAttemptResponse:
    results = attempt.answers_json.get("results", []) if attempt.answers_json else []
    return QuizAttemptResponse(
        id=attempt.id,
        quiz_id=attempt.quiz_id,
        score=float(attempt.score or 0),
        total_questions=attempt.total_questions,
        correct_answers=attempt.correct_answers,
        started_at=attempt.started_at,
        completed_at=attempt.completed_at,
        results=results,
    )


# ===================== QUIZ GENERATE =====================
@router.post("/generate", response_model=QuizGenerateResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("10/minute")
async def generate_quiz(
    request: Request,
    payload: QuizGenerateRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> QuizGenerateResponse:

    generation_service = FeatureGenerationService(session)

    try:
        generated, sources = await generation_service.generate_quiz(
            user_id=current_user.id,
            document_id=payload.document_id,
            difficulty=payload.difficulty,
            question_count=payload.question_count,
            title=payload.title,
        )

    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    except Exception as exc:
        logger.exception("quiz.generate_failed", user_id=current_user.id, error=str(exc))
        raise HTTPException(status_code=502, detail="Failed to generate quiz") from exc

    quiz_service = QuizService(session)

    quiz = await quiz_service.create_quiz(
        user_id=current_user.id,
        document_id=payload.document_id,
        title=payload.title or generated.title,
        difficulty=payload.difficulty,
        questions=[q.model_dump() for q in generated.questions],

        # ✅ FIXED: SAFE SOURCE HANDLING (NO asdict CRASH)
        metadata_json={
            "sources": [
                source.model_dump() if hasattr(source, "model_dump") else dict(source)
                for source in sources
            ]
        },
    )

    return QuizGenerateResponse(
        quiz=_quiz_to_response(quiz),
        sources=[
            SourceReference(**(source.model_dump() if hasattr(source, "model_dump") else dict(source)))
            for source in sources
        ],
    )


# ===================== LIST QUIZZES =====================
@router.get("", response_model=QuizListResponse)
@limiter.limit("30/minute")
async def list_quizzes(
    request: Request,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> QuizListResponse:

    quiz_service = QuizService(session)
    quizzes = await quiz_service.list_quizzes_for_user(user_id=current_user.id)

    return QuizListResponse(
        quizzes=[_quiz_to_response(q) for q in quizzes]
    )


# ===================== GET QUIZ =====================
@router.get("/{quiz_id}", response_model=QuizResponse)
@limiter.limit("60/minute")
async def get_quiz(
    request: Request,
    quiz_id: str,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> QuizResponse:

    quiz_service = QuizService(session)
    quiz = await quiz_service.get_quiz_for_user(
        quiz_id=quiz_id,
        user_id=current_user.id,
    )

    if quiz is None:
        raise HTTPException(status_code=404, detail="Quiz not found")

    return _quiz_to_response(quiz)


# ===================== ATTEMPTS =====================
@router.get("/{quiz_id}/attempts", response_model=QuizAttemptListResponse)
@limiter.limit("60/minute")
async def list_quiz_attempts(
    request: Request,
    quiz_id: str,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> QuizAttemptListResponse:

    quiz_service = QuizService(session)

    quiz = await quiz_service.get_quiz_for_user(
        quiz_id=quiz_id,
        user_id=current_user.id,
    )

    if quiz is None:
        raise HTTPException(status_code=404, detail="Quiz not found")

    attempts = await quiz_service.list_attempts_for_quiz(
        quiz_id=quiz_id,
        user_id=current_user.id,
    )

    return QuizAttemptListResponse(
        attempts=[_attempt_to_response(a) for a in attempts]
    )


# ===================== SUBMIT ATTEMPT =====================
@router.post("/{quiz_id}/attempts", response_model=QuizAttemptResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("20/minute")
async def submit_quiz_attempt(
    request: Request,
    quiz_id: str,
    payload: QuizAttemptCreateRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> QuizAttemptResponse:

    quiz_service = QuizService(session)

    quiz = await quiz_service.get_quiz_for_user(
        quiz_id=quiz_id,
        user_id=current_user.id,
    )

    if quiz is None:
        raise HTTPException(status_code=404, detail="Quiz not found")

    try:
        attempt, results = await quiz_service.create_attempt(
            quiz=quiz,
            user_id=current_user.id,
            started_at=payload.started_at,
            answers=[a.model_dump() for a in payload.answers],
        )

    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    progress_service = ProgressService(session)

    try:
        await progress_service.record_quiz_activity(
            user_id=current_user.id,
            quiz_id=quiz.id,
            document_id=quiz.document_id,
            started_at=attempt.started_at,
            completed_at=attempt.completed_at,
            score=float(attempt.score or 0),
        )
    except Exception as exc:
        logger.exception("quiz.progress_log_failed", quiz_id=quiz.id, error=str(exc))

    return QuizAttemptResponse(
        id=attempt.id,
        quiz_id=attempt.quiz_id,
        score=float(attempt.score or 0),
        total_questions=attempt.total_questions,
        correct_answers=attempt.correct_answers,
        started_at=attempt.started_at,
        completed_at=attempt.completed_at,
        results=results,
    )