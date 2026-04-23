from __future__ import annotations

import asyncio
from dataclasses import dataclass

import fitz
import structlog

from app.services.retry_service import retry_async

logger = structlog.get_logger(__name__)


@dataclass(slots=True)
class ExtractedPage:
    page_number: int
    text: str


@dataclass(slots=True)
class ExtractedDocument:
    pages: list[ExtractedPage]

    @property
    def page_count(self) -> int:
        return len(self.pages)


class PDFExtractionService:
    async def extract_text(self, file_bytes: bytes, *, attempts: int) -> ExtractedDocument:
        async def operation() -> ExtractedDocument:
            return await asyncio.to_thread(self._extract_sync, file_bytes)

        return await retry_async(
            "pdf_extract_text",
            operation,
            attempts=attempts,
        )

    def _extract_sync(self, file_bytes: bytes) -> ExtractedDocument:
        pages: list[ExtractedPage] = []

        with fitz.open(stream=file_bytes, filetype="pdf") as document:
            total_pages = document.page_count
            for page_index in range(total_pages):
                page = document.load_page(page_index)
                text = page.get_text("text").strip()
                pages.append(ExtractedPage(page_number=page_index + 1, text=text))

        logger.info("pdf.extract_completed", page_count=total_pages)
        return ExtractedDocument(pages=pages)
