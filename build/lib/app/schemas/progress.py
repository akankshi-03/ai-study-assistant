from datetime import datetime

from pydantic import BaseModel, Field

from app.models.study_session import StudySessionType


class StudySessionCreateRequest(BaseModel):
    document_id: str | None = None
    chat_session_id: str | None = None
    activity_type: StudySessionType
    started_at: datetime
    ended_at: datetime | None = None
    duration_seconds: int | None = Field(default=None, ge=0)
    metadata: dict = Field(default_factory=dict)


class StudySessionResponse(BaseModel):
    id: str
    document_id: str | None
    chat_session_id: str | None
    activity_type: StudySessionType
    started_at: datetime
    ended_at: datetime | None
    duration_seconds: int | None
    metadata: dict = Field(default_factory=dict)


class ActivityHistoryItem(BaseModel):
    activity_type: str
    occurred_at: datetime
    title: str
    details: dict = Field(default_factory=dict)


class ActivityHistoryResponse(BaseModel):
    items: list[ActivityHistoryItem]


class ProgressOverviewResponse(BaseModel):
    total_study_sessions: int
    total_quiz_attempts: int
    average_quiz_score: float
    best_quiz_score: float
