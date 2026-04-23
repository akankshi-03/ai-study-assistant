from __future__ import annotations

import structlog
from sqlalchemy import delete
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import get_settings
from app.db.session import AsyncSessionLocal
from app.models.document_chunk import DocumentChunk
from app.services.chunking_service import TextChunkingService
from app.services.document_service import DocumentService
from app.services.embedding_service import get_embedding_service
from app.services.pdf_service import PDFExtractionService

logger = structlog.get_logger(__name__)


class DocumentIngestionService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.pdf_service = PDFExtractionService()
        self.chunking_service = TextChunkingService()
        self.embedding_service = get_embedding_service()

    async def process_document(self, *, document_id: str, file_bytes: bytes) -> None:
        async with AsyncSessionLocal() as session:
            document_service = DocumentService(session)
            document = await document_service.get_by_id(document_id)

            if document is None:
                logger.error("document.ingestion_missing_document", document_id=document_id)
                return

            try:
                await document_service.mark_processing(document)
                extracted_document = await self.pdf_service.extract_text(
                    file_bytes,
                    attempts=self.settings.document_processing_max_retries,
                )
                chunks = self.chunking_service.chunk_document(extracted_document)
                if not chunks:
                    raise ValueError("No extractable text was found in the uploaded PDF")
                embeddings = await self.embedding_service.embed_texts([chunk.content for chunk in chunks])

                await session.execute(
                    delete(DocumentChunk).where(DocumentChunk.document_id == document.id),
                )

                for chunk, embedding in zip(chunks, embeddings, strict=True):
                    session.add(
                        DocumentChunk(
                            document_id=document.id,
                            chunk_index=chunk.chunk_index,
                            content=chunk.content,
                            page_number=chunk.page_number,
                            token_count=chunk.token_count,
                            metadata_json=chunk.metadata_json,
                            embedding=embedding,
                        ),
                    )

                await session.commit()
                await document_service.mark_ready(
                    document,
                    page_count=extracted_document.page_count,
                    chunk_count=len(chunks),
                )
                logger.info(
                    "document.ingestion_completed",
                    document_id=document.id,
                    page_count=extracted_document.page_count,
                    chunk_count=len(chunks),
                )
            except Exception as exc:
                if session.in_transaction():
                    await session.rollback()

                error_message = str(exc)
                logger.exception(
                    "document.ingestion_failed",
                    document_id=document.id,
                    error=error_message,
                )
                try:
                    await document_service.mark_failed(document, error_message=error_message)
                except SQLAlchemyError:
                    logger.exception(
                        "document.ingestion_failed_status_update",
                        document_id=document.id,
                    )


document_ingestion_service = DocumentIngestionService()
