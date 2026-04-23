from __future__ import annotations

from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models.summary import SummaryFormat
from app.schemas.quiz import QuizQuestion, QuizQuestionOption
from app.services.document_context_service import DocumentContextService
from app.services.groq_provider import GroqProvider
from app.services.retrieval_service import RetrievedChunk


class GeneratedQuizPayload(BaseModel):
    title: str
    questions: list[QuizQuestion] = Field(min_length=1, max_length=20)


class GeneratedSummaryPayload(BaseModel):
    title: str
    content: str


class FeatureGenerationService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.settings = get_settings()
        self.context_service = DocumentContextService(session)
        self.groq_provider = GroqProvider()

    async def generate_quiz(
        self,
        *,
        user_id: str,
        document_id: str,
        difficulty: str,
        question_count: int,
        title: str | None,
    ) -> tuple[GeneratedQuizPayload, list[RetrievedChunk]]:
        document, chunks = await self.context_service.get_document_with_chunks(
            document_id=document_id,
            user_id=user_id,
        )
        context, sources = self.context_service.build_context(
            chunks,
            document_title=document.title,
            max_chars=self.settings.quiz_context_max_chars,
        )

        schema = {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "questions": {
                    "type": "array",
                    "minItems": question_count,
                    "maxItems": question_count,
                    "items": {
                        "type": "object",
                        "properties": {
                            "question_id": {"type": "string"},
                            "prompt": {"type": "string"},
                            "options": {
                                "type": "array",
                                "minItems": 4,
                                "maxItems": 4,
                                "items": {
                                    "type": "object",
                                    "properties": {
                                        "key": {"type": "string"},
                                        "text": {"type": "string"},
                                    },
                                    "required": ["key", "text"],
                                    "additionalProperties": False,
                                },
                            },
                            "correct_option_key": {"type": "string"},
                            "explanation": {"type": "string"},
                            "source_chunk_ids": {
                                "type": "array",
                                "items": {"type": "string"},
                            },
                        },
                        "required": [
                            "question_id",
                            "prompt",
                            "options",
                            "correct_option_key",
                            "explanation",
                            "source_chunk_ids",
                        ],
                        "additionalProperties": False,
                    },
                },
            },
            "required": ["title", "questions"],
            "additionalProperties": False,
        }

        messages = [
            {
                "role": "system",
                "content": (
                    "Generate a high-quality multiple-choice quiz strictly from the provided document context. "
                    "Do not use outside knowledge. Every question must be answerable from the context. "
                    "Use exactly 4 options per question, only one correct answer, and provide concise explanations."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Document title: {document.title}\n"
                    f"Requested title: {title or document.title}\n"
                    f"Difficulty: {difficulty}\n"
                    f"Question count: {question_count}\n\n"
                    "Document context:\n"
                    f"{context}\n\n"
                    "Return only structured JSON matching the schema. Use source_chunk_ids that refer to the provided chunk ids."
                ),
            },
        ]
        payload = await self.groq_provider.generate_structured_output(
            messages=messages,
            schema_name="quiz_generation",
            json_schema=schema,
        )
        validated = GeneratedQuizPayload.model_validate(payload)

        valid_chunk_ids = {source.chunk_id for source in sources}
        normalized_questions: list[QuizQuestion] = []
        for question in validated.questions:
            source_chunk_ids = [chunk_id for chunk_id in question.source_chunk_ids if chunk_id in valid_chunk_ids]
            if not source_chunk_ids and sources:
                source_chunk_ids = [sources[0].chunk_id]
            normalized_questions.append(
                QuizQuestion(
                    question_id=question.question_id,
                    prompt=question.prompt,
                    options=[
                        QuizQuestionOption(key=option.key, text=option.text) for option in question.options
                    ],
                    correct_option_key=question.correct_option_key,
                    explanation=question.explanation,
                    source_chunk_ids=source_chunk_ids,
                ),
            )

        return GeneratedQuizPayload(title=validated.title, questions=normalized_questions), sources

    async def generate_summary(
        self,
        *,
        user_id: str,
        document_id: str,
        format_value: SummaryFormat,
        title: str | None,
    ) -> tuple[GeneratedSummaryPayload, list[RetrievedChunk]]:
        document, chunks = await self.context_service.get_document_with_chunks(
            document_id=document_id,
            user_id=user_id,
        )
        context, sources = self.context_service.build_context(
            chunks,
            document_title=document.title,
            max_chars=self.settings.summary_context_max_chars,
        )
        format_instruction = {
            SummaryFormat.BRIEF: "Write a concise 1-2 paragraph summary.",
            SummaryFormat.DETAILED: "Write a detailed study summary with clear sections.",
            SummaryFormat.BULLET: "Write a bullet-point summary with the most important takeaways.",
        }[format_value]

        messages = [
            {
                "role": "system",
                "content": (
                    "Summarize strictly from the provided document context. "
                    "Do not add external facts, assumptions, or unsupported conclusions."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Document title: {document.title}\n"
                    f"Requested title: {title or document.title}\n"
                    f"Summary format: {format_value.value}\n"
                    f"Instruction: {format_instruction}\n\n"
                    "Document context:\n"
                    f"{context}\n\n"
                    "Return JSON with keys title and content only."
                ),
            },
        ]
        payload = await self.groq_provider.generate_structured_output(
            messages=messages,
            schema_name="summary_generation",
            json_schema={
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "content": {"type": "string"},
                },
                "required": ["title", "content"],
                "additionalProperties": False,
            },
        )
        validated = GeneratedSummaryPayload.model_validate(payload)
        return validated, sources
