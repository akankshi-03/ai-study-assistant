from __future__ import annotations

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models.summary import SummaryFormat
from app.schemas.quiz import QuizQuestion, QuizQuestionOption
from app.services.document_context_service import DocumentContextService
from app.services.groq_provider import GroqProvider
from app.services.retrieval_service import RetrievedChunk


class GeneratedQuizPayload(BaseModel):
    title: str
    questions: list[dict]


class GeneratedSummaryPayload(BaseModel):
    title: str
    content: str


class FeatureGenerationService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.settings = get_settings()
        self.context_service = DocumentContextService(session)
        self.groq_provider = GroqProvider()

    # ================= QUIZ =================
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

        if not chunks:
            raise ValueError("Document not indexed yet")

        # ---------------- FIX 1: Better chunk filtering ----------------
        chunks = [c for c in chunks if c.content and len(c.content.strip()) > 30]
        chunks = chunks[:20]

        # ---------------- FIX 2: Simple rerank (no dependency) ----------------
        query_terms = set(document.title.lower().split())

        def score(chunk):
            text = chunk.content.lower()
            return sum(1 for t in query_terms if t in text)

        chunks = sorted(chunks, key=score, reverse=True)[:8]

        # ---------------- FIX 3: Safe context building ----------------
        context = "\n\n".join(
            f"[Page {c.page_number}]\n{c.content}"
            for c in chunks
        )

        _, sources = self.context_service.build_context(
            chunks,
            document_title=document.title,
        )

        messages = [
            {
                "role": "system",
                "content": (
                    "You are a strict RAG-based quiz generator.\n"
                    "RULES:\n"
                    "1. Use ONLY the provided context.\n"
                    "2. Do NOT use outside knowledge.\n"
                    "3. If context is weak, still generate best possible questions from it.\n"
                    "4. Return ONLY valid JSON.\n"
                    "5. No explanation, no markdown.\n"
                ),
            },
            {
                "role": "user",
                "content": f"""
Title: {document.title}
Difficulty: {difficulty}
Question count: {question_count}

Context:
{context}

Return JSON:
{{
  "title": "...",
  "questions": [
    {{
      "question_id": "1",
      "prompt": "...",
      "options": [
        {{"key": "A", "text": "..."}},
        {{"key": "B", "text": "..."}},
        {{"key": "C", "text": "..."}},
        {{"key": "D", "text": "..."}}
      ],
      "correct_option_key": "A",
      "explanation": "..."
    }}
  ]
}}
""",
            },
        ]

        payload = await self.groq_provider.generate_json_object(messages=messages)

        # ---------------- FIX 4: Safe validation ----------------
        if not isinstance(payload, dict):
            raise ValueError("LLM returned invalid response")

        questions = payload.get("questions", [])
        if not isinstance(questions, list):
            questions = []

        normalized_questions: list[QuizQuestion] = []

        for idx, q in enumerate(questions):
            if not isinstance(q, dict):
                continue

            options_raw = q.get("options", [])
            options: list[QuizQuestionOption] = []

            for o in options_raw if isinstance(options_raw, list) else []:
                if isinstance(o, dict):
                    options.append(
                        QuizQuestionOption(
                            key=o.get("key", ""),
                            text=o.get("text", "")
                        )
                    )

            normalized_questions.append(
                QuizQuestion(
                    question_id=q.get("question_id", str(idx + 1)),
                    prompt=q.get("prompt", ""),
                    options=options,
                    correct_option_key=q.get("correct_option_key", ""),
                    explanation=q.get("explanation", ""),
                    source_chunk_ids=[c.chunk_id for c in sources] if sources else [],
                )
            )

        return (
            GeneratedQuizPayload(
                title=payload.get("title", document.title),
                questions=[q.model_dump() for q in normalized_questions],
            ),
            sources,
        )

    # ================= SUMMARY =================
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

        if not chunks:
            raise ValueError("Document not indexed")

        # ---------------- FIX 1: filter chunks ----------------
        chunks = [c for c in chunks if c.content and len(c.content.strip()) > 30]
        chunks = chunks[:8]

        context = "\n\n".join(
            f"[Page {c.page_number}]\n{c.content}"
            for c in chunks
        )

        _, sources = self.context_service.build_context(
            chunks,
            document_title=document.title,
        )

        messages = [
            {
                "role": "system",
                "content": (
                    "You are a strict RAG summarizer.\n"
                    "RULES:\n"
                    "1. Use ONLY given context.\n"
                    "2. Do NOT hallucinate.\n"
                    "3. Return ONLY JSON.\n"
                ),
            },
            {
                "role": "user",
                "content": f"""
Title: {document.title}
Format: {format_value.value}

Context:
{context}

Return JSON:
{{ "title": "...", "content": "..." }}
""",
            },
        ]

        payload = await self.groq_provider.generate_json_object(messages=messages)

        # ---------------- FIX 2: safety ----------------
        if not isinstance(payload, dict):
            raise ValueError("Invalid summary response")

        if "content" not in payload:
            payload["content"] = ""

        return GeneratedSummaryPayload.model_validate(payload), sources