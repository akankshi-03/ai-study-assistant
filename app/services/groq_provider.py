from __future__ import annotations

import json

import httpx
import structlog

from app.core.config import get_settings
from app.services.retry_service import retry_async

logger = structlog.get_logger(__name__)


class GroqProvider:
    def __init__(self) -> None:
        self.settings = get_settings()

    async def generate_chat_completion(self, *, messages: list[dict[str, str]]) -> str:
        payload = await self._create_chat_completion(
            messages=messages,
            extra_body={"temperature": 0.2},
        )
        content = payload["choices"][0]["message"]["content"].strip()
        logger.info(
            "groq.chat_completion_completed",
            model=self.settings.groq_model,
            prompt_messages=len(messages),
        )
        return content

    async def generate_json_object(self, *, messages: list[dict[str, str]]) -> dict:
        payload = await self._create_chat_completion(
            messages=messages,
            extra_body={
                "temperature": 0.2,
                "response_format": {"type": "json_object"},
            },
        )
        content = payload["choices"][0]["message"]["content"].strip()
        return json.loads(content)

    async def generate_structured_output(
        self,
        *,
        messages: list[dict[str, str]],
        schema_name: str,
        json_schema: dict,
    ) -> dict:
        payload = await self._create_chat_completion(
            messages=messages,
            extra_body={
                "temperature": 0.2,
                "response_format": {
                    "type": "json_schema",
                    "json_schema": {
                        "name": schema_name,
                        "strict": False,
                        "schema": json_schema,
                    },
                },
            },
        )
        content = payload["choices"][0]["message"]["content"].strip()
        return json.loads(content)

    async def _create_chat_completion(
        self,
        *,
        messages: list[dict[str, str]],
        extra_body: dict,
    ) -> dict:
        async def operation() -> dict:
            async with httpx.AsyncClient(timeout=self.settings.groq_timeout_seconds) as client:
                response = await client.post(
                    f"{self.settings.groq_api_base_url.rstrip('/')}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.settings.groq_api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": self.settings.groq_model,
                        "messages": messages,
                        **extra_body,
                    },
                )
                response.raise_for_status()
                return response.json()

        return await retry_async(
            "groq_chat_completion",
            operation,
            attempts=self.settings.document_processing_max_retries,
            retry_exceptions=(httpx.HTTPError, KeyError, ValueError, json.JSONDecodeError),
        )
