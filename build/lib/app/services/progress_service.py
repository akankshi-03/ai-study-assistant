from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models.quiz_attempt import QuizAttempt
from app.models.study_session import StudySession
from app.models.study_session import StudySessionType


class ProgressService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.settings = get_settings()

    async def create_study_session(
        self,
        *,
        user_id: str,
        document_id: str | None,
        chat_session_id: str | None,
        activity_type,
        started_at: datetime,
        ended_at: datetime | None,
        duration_seconds: int | None,
        metadata_json: dict,
    ) -> StudySession:
        if ended_at is not None and ended_at < started_at:
            raise ValueError("ended_at must be greater than or equal to started_at")
        if ended_at is not None and duration_seconds is None:
            duration_seconds = max(0, int((ended_at - started_at).total_seconds()))

        study_session = StudySession(
            user_id=user_id,
            document_id=document_id,
            chat_session_id=chat_session_id,
            activity_type=activity_type,
            started_at=started_at,
            ended_at=ended_at,
            duration_seconds=duration_seconds,
            metadata_json=metadata_json,
        )
        self.session.add(study_session)
        await self.session.commit()
        await self.session.refresh(study_session)
        return study_session

    async def record_quiz_activity(
        self,
        *,
        user_id: str,
        quiz_id: str,
        document_id: str | None,
        started_at: datetime,
        completed_at: datetime,
        score: float,
    ) -> StudySession:
        return await self.create_study_session(
            user_id=user_id,
            document_id=document_id,
            chat_session_id=None,
            activity_type=StudySessionType.QUIZ,
            started_at=started_at,
            ended_at=completed_at,
            duration_seconds=max(0, int((completed_at - started_at).total_seconds())),
            metadata_json={"quiz_id": quiz_id, "score": score},
        )

    async def record_summary_activity(
        self,
        *,
        user_id: str,
        summary_id: str,
        document_id: str,
    ) -> StudySession:
        now = datetime.now(UTC)
        return await self.create_study_session(
            user_id=user_id,
            document_id=document_id,
            chat_session_id=None,
            activity_type=StudySessionType.SUMMARY,
            started_at=now,
            ended_at=now,
            duration_seconds=0,
            metadata_json={"summary_id": summary_id},
        )

    async def get_activity_history(self, *, user_id: str) -> list[dict]:
        study_sessions_result = await self.session.execute(
            select(StudySession)
            .where(StudySession.user_id == user_id)
            .order_by(StudySession.started_at.desc())
            .limit(self.settings.activity_history_limit),
        )
        study_sessions = list(study_sessions_result.scalars().all())

        items: list[dict] = []

        for session in study_sessions:
            items.append(
                {
                    "activity_type": session.activity_type.value,
                    "occurred_at": session.started_at,
                    "title": f"{session.activity_type.value.title()} session",
                    "details": {
                        "study_session_id": session.id,
                        "document_id": session.document_id,
                        "chat_session_id": session.chat_session_id,
                        "duration_seconds": session.duration_seconds,
                        **(session.metadata_json or {}),
                    },
                },
            )

        items.sort(key=lambda item: item["occurred_at"], reverse=True)
        return items[: self.settings.activity_history_limit]

    async def get_overview(self, *, user_id: str) -> dict:
        total_study_sessions = await self.session.scalar(
            select(func.count()).select_from(StudySession).where(StudySession.user_id == user_id),
        )
        quiz_stats = await self.session.execute(
            select(
                func.count(QuizAttempt.id),
                func.avg(QuizAttempt.score),
                func.max(QuizAttempt.score),
            ).where(QuizAttempt.user_id == user_id),
        )
        total_quiz_attempts, average_quiz_score, best_quiz_score = quiz_stats.one()
        return {
            "total_study_sessions": int(total_study_sessions or 0),
            "total_quiz_attempts": int(total_quiz_attempts or 0),
            "average_quiz_score": round(float(average_quiz_score or 0), 2),
            "best_quiz_score": round(float(best_quiz_score or 0), 2),
        }
