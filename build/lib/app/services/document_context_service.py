from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document import Document, DocumentStatus
from app.models.document_chunk import DocumentChunk
from app.services.retrieval_service import RetrievedChunk


class DocumentContextService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_document_with_chunks(
        self,
        *,
        document_id: str,
        user_id: str,
    ) -> tuple[Document, list[DocumentChunk]]:
        document_result = await self.session.execute(
            select(Document).where(
                Document.id == document_id,
                Document.user_id == user_id,
            ),
        )
        document = document_result.scalar_one_or_none()
        if document is None:
            raise ValueError("Document not found")
        if document.status != DocumentStatus.READY:
            raise ValueError("Document is not ready")

        chunks_result = await self.session.execute(
            select(DocumentChunk)
            .where(DocumentChunk.document_id == document.id)
            .order_by(DocumentChunk.chunk_index.asc()),
        )
        chunks = list(chunks_result.scalars().all())
        if not chunks:
            raise ValueError("No indexed document content is available")
        return document, chunks

    @staticmethod
    def build_context(
        chunks: list[DocumentChunk],
        *,
        document_title: str,
        max_chars: int,
    ) -> tuple[str, list[RetrievedChunk]]:
        total_chars = 0
        context_blocks: list[str] = []
        sources: list[RetrievedChunk] = []

        for chunk in chunks:
            block = f"[Chunk {chunk.chunk_index} | page {chunk.page_number or 'unknown'}]\n{chunk.content}"
            if context_blocks and total_chars + len(block) > max_chars:
                break
            trimmed_block = block[: max_chars - total_chars] if total_chars + len(block) > max_chars else block
            context_blocks.append(trimmed_block)
            total_chars += len(trimmed_block)
            sources.append(
                RetrievedChunk(
                    chunk_id=chunk.id,
                    document_id=chunk.document_id,
                    document_title=document_title,
                    chunk_index=chunk.chunk_index,
                    page_number=chunk.page_number,
                    content=chunk.content,
                    similarity_score=None,
                ),
            )
            if total_chars >= max_chars:
                break

        return "\n\n".join(context_blocks), sources
