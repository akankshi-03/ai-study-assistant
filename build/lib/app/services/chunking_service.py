from __future__ import annotations

from dataclasses import dataclass

from app.core.config import get_settings
from app.services.pdf_service import ExtractedDocument


@dataclass(slots=True)
class ChunkPayload:
    chunk_index: int
    content: str
    page_number: int | None
    token_count: int
    metadata_json: dict


class TextChunkingService:
    def __init__(self) -> None:
        self.settings = get_settings()
        if self.settings.document_chunk_overlap >= self.settings.document_chunk_size:
            raise ValueError("DOCUMENT_CHUNK_OVERLAP must be smaller than DOCUMENT_CHUNK_SIZE")

    def chunk_document(self, extracted_document: ExtractedDocument) -> list[ChunkPayload]:
        chunks: list[ChunkPayload] = []
        chunk_index = 0
        step = self.settings.document_chunk_size - self.settings.document_chunk_overlap

        for page in extracted_document.pages:
            words = page.text.split()
            if not words:
                continue

            for start in range(0, len(words), step):
                window = words[start : start + self.settings.document_chunk_size]
                if not window:
                    continue

                content = " ".join(window).strip()
                if not content:
                    continue

                chunks.append(
                    ChunkPayload(
                        chunk_index=chunk_index,
                        content=content,
                        page_number=page.page_number,
                        token_count=len(window),
                        metadata_json={
                            "page_number": page.page_number,
                            "word_start": start,
                            "word_end": start + len(window),
                        },
                    ),
                )
                chunk_index += 1

        return chunks
