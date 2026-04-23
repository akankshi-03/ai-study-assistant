from __future__ import annotations

import asyncio
from functools import lru_cache
from threading import Lock

import structlog
from sentence_transformers import SentenceTransformer

from app.core.config import get_settings
from app.services.retry_service import retry_async

logger = structlog.get_logger(__name__)


class EmbeddingService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self._model: SentenceTransformer | None = None
        self._model_lock = Lock()

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []

        async def operation() -> list[list[float]]:
            return await asyncio.to_thread(self._embed_sync, texts)

        return await retry_async(
            "embed_texts",
            operation,
            attempts=self.settings.document_processing_max_retries,
        )

    def _get_model(self) -> SentenceTransformer:
        if self._model is None:
            with self._model_lock:
                if self._model is None:
                    self._model = SentenceTransformer(self.settings.embedding_model_name)
                    logger.info("embedding.model_loaded", model_name=self.settings.embedding_model_name)
        return self._model

    def _embed_sync(self, texts: list[str]) -> list[list[float]]:
        model = self._get_model()
        embeddings = model.encode(
            texts,
            batch_size=self.settings.embedding_batch_size,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )
        return embeddings.tolist()


@lru_cache
def get_embedding_service() -> EmbeddingService:
    return EmbeddingService()
