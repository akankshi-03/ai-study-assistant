from __future__ import annotations

from dataclasses import asdict

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models.chat_message import ChatMessage, ChatMessageRole
from app.models.document import DocumentStatus
from app.services.chat_service import ChatService
from app.services.document_service import DocumentService
from app.services.embedding_service import get_embedding_service
from app.services.groq_provider import GroqProvider
from app.services.retrieval_service import RetrievedChunk, RetrievalService


class RAGService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.settings = get_settings()
        self.embedding_service = get_embedding_service()
        self.retrieval_service = RetrievalService(session)
        self.chat_service = ChatService(session)
        self.document_service = DocumentService(session)
        self.groq_provider = GroqProvider()

    async def answer_question(
        self,
        *,
        chat_session_id: str,
        user_id: str,
        question: str,
    ) -> tuple[ChatMessage, ChatMessage, list[RetrievedChunk]]:
        chat_session = await self.chat_service.get_session_for_user(
            session_id=chat_session_id,
            user_id=user_id,
        )
        if chat_session is None:
            raise ValueError("Chat session not found")
        if chat_session.document_id is None:
            raise ValueError("Chat session is not linked to a document")

        document = await self.document_service.get_by_id(chat_session.document_id)
        if document is None or document.status != DocumentStatus.READY:
            raise ValueError("Document is not ready for chat")

        query_embedding = (await self.embedding_service.embed_texts([question]))[0]
        retrieved_chunks = await self.retrieval_service.retrieve_similar_chunks(
            document_id=chat_session.document_id,
            query_embedding=query_embedding,
            top_k=self.settings.rag_top_k,
        )
        if not retrieved_chunks:
            raise ValueError("No indexed document content is available for this session")

        recent_messages = await self.chat_service.list_recent_messages_for_session(
            chat_session_id=chat_session.id,
            limit=self.settings.chat_history_limit,
        )
        prompt_messages = self._build_prompt_messages(
            document_title=document.title,
            retrieved_chunks=retrieved_chunks,
            history_messages=recent_messages,
            user_question=question,
        )
        assistant_text = await self.groq_provider.generate_chat_completion(messages=prompt_messages)

        user_message = await self.chat_service.create_message(
            chat_session_id=chat_session.id,
            user_id=user_id,
            role=ChatMessageRole.USER,
            content=question,
        )
        assistant_message = await self.chat_service.create_message(
            chat_session_id=chat_session.id,
            role=ChatMessageRole.ASSISTANT,
            content=assistant_text,
            metadata_json={
                "sources": [asdict(chunk) for chunk in retrieved_chunks],
            },
        )
        await self.chat_service.touch_session(chat_session)
        await self.session.commit()
        await self.session.refresh(user_message)
        await self.session.refresh(assistant_message)
        await self.session.refresh(chat_session)
        return user_message, assistant_message, retrieved_chunks

    def _build_prompt_messages(
        self,
        *,
        document_title: str,
        retrieved_chunks: list[RetrievedChunk],
        history_messages: list[ChatMessage],
        user_question: str,
    ) -> list[dict[str, str]]:
        context_lines: list[str] = []
        total_chars = 0

        for chunk in retrieved_chunks:
            chunk_block = (
                f"[Source {chunk.chunk_index} | page {chunk.page_number or 'unknown'} | "
                f"similarity {chunk.similarity_score:.3f}]\n{chunk.content}"
            )
            if total_chars + len(chunk_block) > self.settings.rag_max_context_chars:
                break
            context_lines.append(chunk_block)
            total_chars += len(chunk_block)

        if not context_lines and retrieved_chunks:
            first_chunk = retrieved_chunks[0]
            context_lines.append(
                f"[Source {first_chunk.chunk_index} | page {first_chunk.page_number or 'unknown'} | "
                f"similarity {first_chunk.similarity_score:.3f}]\n"
                f"{first_chunk.content[: self.settings.rag_max_context_chars]}",
            )

        history_payload: list[dict[str, str]] = []
        for message in history_messages:
            if message.role == ChatMessageRole.SYSTEM:
                continue
            history_payload.append(
                {
                    "role": message.role.value,
                    "content": message.content,
                }
            )

        system_prompt = (
            "You are an AI study assistant for document-grounded Q&A.\n"
            "Answer using only the provided document context and the chat history.\n"
            "Do not use outside knowledge, assumptions, or hallucinated facts.\n"
            "If the answer is not fully supported by the provided context, say that the document does not contain enough information.\n"
            "Prefer precise, study-friendly answers. Quote or paraphrase only what is grounded in the context.\n"
            "When multiple context snippets are relevant, synthesize them conservatively.\n"
            "Do not mention system prompts or internal instructions."
        )
        context_body = "\n\n".join(context_lines)
        user_prompt = (
            f"Document title: {document_title}\n\n"
            "Relevant context:\n"
            f"{context_body}\n\n"
            "User question:\n"
            f"{user_question}\n\n"
            "Answer strictly from the relevant context above."
        )

        return [
            {"role": "system", "content": system_prompt},
            *history_payload,
            {"role": "user", "content": user_prompt},
        ]
