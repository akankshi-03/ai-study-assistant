from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document import Document, DocumentStatus
from app.models.document_chunk import DocumentChunk


@dataclass(slots=True)
class RetrievedChunk:
    chunk_id: str
    document_id: str
    document_title: str
    chunk_index: int
    page_number: int | None
    content: str
    similarity_score: float


class RetrievalService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def retrieve_similar_chunks(
        self,
        *,
        document_id: str,
        query_embedding: list[float],
        top_k: int,
    ) -> list[RetrievedChunk]:
        distance = DocumentChunk.embedding.cosine_distance(query_embedding)
        statement: Select = (
            select(
                DocumentChunk.id,
                DocumentChunk.document_id,
                Document.title,
                DocumentChunk.chunk_index,
                DocumentChunk.page_number,
                DocumentChunk.content,
                distance.label("distance"),
            )
            .join(Document, Document.id == DocumentChunk.document_id)
            .where(
                DocumentChunk.document_id == document_id,
                Document.status == DocumentStatus.READY,
                DocumentChunk.embedding.isnot(None),
            )
            .order_by(distance.asc())
            .limit(top_k)
        )
        result = await self.session.execute(statement)

        retrieved: list[RetrievedChunk] = []
        for row in result.all():
            similarity_score = max(0.0, 1.0 - float(row.distance))
            retrieved.append(
                RetrievedChunk(
                    chunk_id=row.id,
                    document_id=row.document_id,
                    document_title=row.title,
                    chunk_index=row.chunk_index,
                    page_number=row.page_number,
                    content=row.content,
                    similarity_score=similarity_score,
                ),
            )
        return retrieved
