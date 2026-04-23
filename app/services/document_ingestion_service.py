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
                # Step 1: mark processing
                await document_service.mark_processing(document)

                # Step 2: extract PDF text
                extracted_document = await self.pdf_service.extract_text(
                    file_bytes,
                    attempts=self.settings.document_processing_max_retries,
                )

                # Step 3: chunk text
                chunks = self.chunking_service.chunk_document(extracted_document)

                if not chunks:
                    raise ValueError("No extractable text found in PDF")

                # Step 4: generate embeddings
                embeddings = await self.embedding_service.embed_texts(
                    [chunk.content for chunk in chunks]
                )

                # CRITICAL VALIDATION (FIXED BUG)
                if not embeddings:
                    raise ValueError("Embedding generation failed (empty result)")

                if len(embeddings) != len(chunks):
                    raise ValueError(
                        f"Embedding mismatch: chunks={len(chunks)}, embeddings={len(embeddings)}"
                    )

                # Step 5: clear old chunks
                await session.execute(
                    delete(DocumentChunk).where(DocumentChunk.document_id == document.id)
                )

                # Step 6: store chunks + embeddings
                for i in range(len(chunks)):
                    session.add(
                        DocumentChunk(
                            document_id=document.id,
                            chunk_index=chunks[i].chunk_index,
                            content=chunks[i].content,
                            page_number=chunks[i].page_number,
                            token_count=chunks[i].token_count,
                            metadata_json=chunks[i].metadata_json,
                            embedding=embeddings[i],
                        )
                    )

                # Step 7: commit BEFORE marking ready
                await session.commit()

                # Step 8: mark ready ONLY after success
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
                error_message = str(exc)

                logger.exception(
                    "document.ingestion_failed",
                    document_id=document.id,
                    error=error_message,
                )

                if session.in_transaction():
                    await session.rollback()

                try:
                    await document_service.mark_failed(
                        document,
                        error_message=error_message,
                    )
                except SQLAlchemyError:
                    logger.exception(
                        "document.ingestion_failed_status_update",
                        document_id=document.id,
                    )

                return


document_ingestion_service = DocumentIngestionService()