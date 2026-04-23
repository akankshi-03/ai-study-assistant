from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.quiz import Quiz, QuizStatus
from app.models.quiz_attempt import QuizAttempt
from app.schemas.quiz import QuizAttemptQuestionResult, QuizQuestion


class QuizService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_quiz(
        self,
        *,
        user_id: str,
        document_id: str,
        title: str,
        difficulty: str,
        questions: list[dict],
        metadata_json: dict,
    ) -> Quiz:
        quiz = Quiz(
            user_id=user_id,
            document_id=document_id,
            title=title,
            quiz_type="mcq",
            difficulty=difficulty,
            question_count=len(questions),
            status=QuizStatus.GENERATED,
            questions_json=questions,
            metadata_json=metadata_json,
        )
        self.session.add(quiz)
        await self.session.commit()
        await self.session.refresh(quiz)
        return quiz

    async def get_quiz_for_user(self, *, quiz_id: str, user_id: str) -> Quiz | None:
        result = await self.session.execute(
            select(Quiz).where(
                Quiz.id == quiz_id,
                Quiz.user_id == user_id,
            ),
        )
        return result.scalar_one_or_none()

    async def list_quizzes_for_user(self, *, user_id: str) -> list[Quiz]:
        result = await self.session.execute(
            select(Quiz).where(Quiz.user_id == user_id).order_by(Quiz.created_at.desc()),
        )
        return list(result.scalars().all())

    async def create_attempt(
        self,
        *,
        quiz: Quiz,
        user_id: str,
        started_at: datetime,
        answers: list[dict],
    ) -> tuple[QuizAttempt, list[QuizAttemptQuestionResult]]:
        question_map = {
            question["question_id"]: QuizQuestion.model_validate(question)
            for question in quiz.questions_json
        }
        submitted_answers: dict[str, str] = {}
        for answer in answers:
            question_id = answer["question_id"]
            if question_id in submitted_answers:
                raise ValueError(f"Duplicate answer submitted for question '{question_id}'")
            if question_id not in question_map:
                raise ValueError(f"Unknown question_id '{question_id}' in submission")
            submitted_answers[question_id] = answer["selected_option_key"]

        results: list[QuizAttemptQuestionResult] = []
        correct_answers = 0

        for question_id, question in question_map.items():
            selected_option_key = submitted_answers.get(question_id, "")
            is_correct = selected_option_key == question.correct_option_key
            if is_correct:
                correct_answers += 1

            results.append(
                QuizAttemptQuestionResult(
                    question_id=question_id,
                    selected_option_key=selected_option_key,
                    correct_option_key=question.correct_option_key,
                    is_correct=is_correct,
                    explanation=question.explanation,
                ),
            )

        total_questions = len(question_map)
        score = round((correct_answers / total_questions) * 100, 2) if total_questions else 0.0
        completed_at = datetime.now(UTC)

        attempt = QuizAttempt(
            quiz_id=quiz.id,
            user_id=user_id,
            score=score,
            total_questions=total_questions,
            correct_answers=correct_answers,
            started_at=started_at,
            completed_at=completed_at,
            answers_json={
                "submitted_answers": answers,
                "results": [result.model_dump() for result in results],
            },
        )
        self.session.add(attempt)
        await self.session.commit()
        await self.session.refresh(attempt)
        return attempt, results

    async def list_attempts_for_quiz(
        self,
        *,
        quiz_id: str,
        user_id: str,
    ) -> list[QuizAttempt]:
        result = await self.session.execute(
            select(QuizAttempt)
            .join(Quiz, Quiz.id == QuizAttempt.quiz_id)
            .where(
                QuizAttempt.quiz_id == quiz_id,
                QuizAttempt.user_id == user_id,
            )
            .order_by(QuizAttempt.completed_at.desc(), QuizAttempt.created_at.desc()),
        )
        return list(result.scalars().all())
