from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.models.quiz import QuizStatus
from app.schemas.feature_common import SourceReference


class QuizQuestionOption(BaseModel):
    key: str = Field(min_length=1, max_length=5)
    text: str = Field(min_length=1, max_length=500)


class QuizQuestion(BaseModel):
    question_id: str
    prompt: str = Field(min_length=1, max_length=2000)
    options: list[QuizQuestionOption] = Field(min_length=2, max_length=6)
    correct_option_key: str = Field(min_length=1, max_length=5)
    explanation: str = Field(min_length=1, max_length=2000)
    source_chunk_ids: list[str] = Field(default_factory=list, max_length=10)


class QuizGenerateRequest(BaseModel):
    document_id: str
    title: str | None = None
    difficulty: Literal["easy", "medium", "hard"] = "medium"
    question_count: int = Field(default=5, ge=1, le=20)


class QuizResponse(BaseModel):
    id: str
    document_id: str | None
    title: str
    quiz_type: str
    difficulty: str
    question_count: int
    status: QuizStatus
    questions: list[QuizQuestion]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class QuizAttemptAnswer(BaseModel):
    question_id: str
    selected_option_key: str = Field(min_length=1, max_length=5)


class QuizAttemptCreateRequest(BaseModel):
    answers: list[QuizAttemptAnswer] = Field(min_length=1)
    started_at: datetime


class QuizAttemptQuestionResult(BaseModel):
    question_id: str
    selected_option_key: str
    correct_option_key: str
    is_correct: bool
    explanation: str


class QuizAttemptResponse(BaseModel):
    id: str
    quiz_id: str
    score: float
    total_questions: int
    correct_answers: int
    started_at: datetime
    completed_at: datetime
    results: list[QuizAttemptQuestionResult]

    model_config = ConfigDict(from_attributes=True)


class QuizListResponse(BaseModel):
    quizzes: list[QuizResponse]


class QuizAttemptListResponse(BaseModel):
    attempts: list[QuizAttemptResponse]


class QuizGenerateResponse(BaseModel):
    quiz: QuizResponse
    sources: list[SourceReference]
