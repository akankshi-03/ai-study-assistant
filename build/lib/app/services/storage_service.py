from urllib.parse import quote

import httpx
import structlog

from app.core.config import get_settings
from app.services.retry_service import retry_async

logger = structlog.get_logger(__name__)


class SupabaseStorageService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.base_url = str(self.settings.supabase_url).rstrip("/")

    async def upload_file(
        self,
        *,
        path: str,
        content: bytes,
        content_type: str,
    ) -> str:
        async def operation() -> str:
            upload_url = (
                f"{self.base_url}/storage/v1/object/"
                f"{self.settings.supabase_storage_bucket}/{quote(path, safe='/')}"
            )
            headers = {
                "Authorization": f"Bearer {self.settings.supabase_service_role_key}",
                "apikey": self.settings.supabase_service_role_key,
                "Content-Type": content_type,
                "x-upsert": "false",
            }

            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(upload_url, headers=headers, content=content)
                response.raise_for_status()

            logger.info(
                "storage.upload_completed",
                bucket=self.settings.supabase_storage_bucket,
                path=path,
                bytes_uploaded=len(content),
            )
            return path

        return await retry_async(
            "supabase_storage_upload",
            operation,
            attempts=self.settings.document_processing_max_retries,
            retry_exceptions=(httpx.HTTPError,),
        )

    async def delete_file(self, *, path: str) -> None:
        async def operation() -> None:
            delete_url = f"{self.base_url}/storage/v1/object/{self.settings.supabase_storage_bucket}/{quote(path, safe='/')}"
            headers = {
                "Authorization": f"Bearer {self.settings.supabase_service_role_key}",
                "apikey": self.settings.supabase_service_role_key,
            }

            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.delete(delete_url, headers=headers)
                if response.status_code not in {200, 204, 404}:
                    response.raise_for_status()

            logger.info(
                "storage.delete_completed",
                bucket=self.settings.supabase_storage_bucket,
                path=path,
            )

        await retry_async(
            "supabase_storage_delete",
            operation,
            attempts=self.settings.document_processing_max_retries,
            retry_exceptions=(httpx.HTTPError,),
        )
