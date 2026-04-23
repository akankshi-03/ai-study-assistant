from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.document import DocumentStatus


class DocumentUploadResponse(BaseModel):
    id: str
    title: str
    original_filename: str
    status: DocumentStatus
    storage_path: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DocumentResponse(BaseModel):
    id: str
    title: str
    original_filename: str
    status: DocumentStatus
    storage_path: str
    mime_type: str
    file_size: int
    page_count: int | None
    processing_error: str | None
    metadata_json: dict
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DocumentListResponse(BaseModel):
    documents: list[DocumentResponse]
