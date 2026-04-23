from __future__ import annotations

from hashlib import sha256

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document import Document, DocumentStatus


class DocumentService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_id(self, document_id: str) -> Document | None:
        result = await self.session.execute(select(Document).where(Document.id == document_id))
        return result.scalar_one_or_none()

    async def get_by_id_for_user(self, *, document_id: str, user_id: str) -> Document | None:
        result = await self.session.execute(
            select(Document).where(
                Document.id == document_id,
                Document.user_id == user_id,
            ),
        )
        return result.scalar_one_or_none()

    async def list_for_user(self, *, user_id: str) -> list[Document]:
        result = await self.session.execute(
            select(Document)
            .where(Document.user_id == user_id)
            .order_by(Document.created_at.desc()),
        )
        return list(result.scalars().all())

    async def get_by_checksum_for_user(self, *, user_id: str, checksum: str) -> Document | None:
        result = await self.session.execute(
            select(Document).where(
                Document.user_id == user_id,
                Document.checksum == checksum,
            ),
        )
        return result.scalar_one_or_none()

    async def create_document(
        self,
        *,
        user_id: str,
        title: str,
        original_filename: str,
        storage_bucket: str,
        storage_path: str,
        mime_type: str,
        file_size: int,
        checksum: str,
    ) -> Document:
        document = Document(
            user_id=user_id,
            title=title,
            original_filename=original_filename,
            storage_bucket=storage_bucket,
            storage_path=storage_path,
            mime_type=mime_type,
            file_size=file_size,
            checksum=checksum,
            status=DocumentStatus.UPLOADED,
            metadata_json={},
        )
        self.session.add(document)
        await self.session.commit()
        await self.session.refresh(document)
        return document

    async def mark_processing(self, document: Document) -> None:
        document.status = DocumentStatus.PROCESSING
        document.processing_error = None
        await self.session.commit()

    async def mark_ready(self, document: Document, *, page_count: int, chunk_count: int) -> None:
        document.status = DocumentStatus.READY
        document.page_count = page_count
        document.processing_error = None
        document.metadata_json = {
            **(document.metadata_json or {}),
            "chunk_count": chunk_count,
        }
        await self.session.commit()

    async def mark_failed(self, document: Document, *, error_message: str) -> None:
        document.status = DocumentStatus.FAILED
        document.processing_error = error_message[:2000]
        await self.session.commit()

    @staticmethod
    def calculate_checksum(file_bytes: bytes) -> str:
        return sha256(file_bytes).hexdigest()
