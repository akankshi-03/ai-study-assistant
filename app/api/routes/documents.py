from __future__ import annotations

from pathlib import Path
from uuid import uuid4

import structlog
from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, Request, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.auth import get_current_user
from app.core.config import get_settings
from app.core.rate_limit import limiter
from app.db.session import get_db_session
from app.models.user import User
from app.schemas.document import DocumentListResponse, DocumentResponse, DocumentUploadResponse
from app.services.document_ingestion_service import document_ingestion_service
from app.services.document_service import DocumentService
from app.services.storage_service import SupabaseStorageService

settings = get_settings()
router = APIRouter(prefix=f"{settings.api_v1_prefix}/documents", tags=["documents"])
logger = structlog.get_logger(__name__)


@router.get("", response_model=DocumentListResponse)
@limiter.limit("60/minute")
async def list_documents(
    request: Request,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> DocumentListResponse:
    document_service = DocumentService(session)
    documents = await document_service.list_for_user(user_id=current_user.id)
    return DocumentListResponse(documents=[DocumentResponse.model_validate(document) for document in documents])


@router.get("/{document_id}", response_model=DocumentResponse)
@limiter.limit("60/minute")
async def get_document(
    request: Request,
    document_id: str,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> DocumentResponse:
    document_service = DocumentService(session)
    document = await document_service.get_by_id_for_user(document_id=document_id, user_id=current_user.id)
    if document is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    return DocumentResponse.model_validate(document)


@router.post("/upload", response_model=DocumentUploadResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("10/minute")
async def upload_document(
    request: Request,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    title: str | None = Form(default=None),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> DocumentUploadResponse:
    original_filename = file.filename or f"{uuid4()}.pdf"
    if file.content_type not in {"application/pdf", "application/octet-stream"} and not original_filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only PDF uploads are supported")

    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty")
    if not file_bytes.startswith(b"%PDF"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid PDF file")

    if len(file_bytes) > settings.max_upload_size_bytes:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="File exceeds upload size limit")

    document_service = DocumentService(session)
    checksum = document_service.calculate_checksum(file_bytes)
    existing_document = await document_service.get_by_checksum_for_user(
        user_id=current_user.id,
        checksum=checksum,
    )
    if existing_document is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This document has already been uploaded",
        )

    document_title = title.strip() if title and title.strip() else Path(original_filename).stem
    storage_path = f"{current_user.id}/{uuid4()}-{Path(original_filename).name}"
    storage_service = SupabaseStorageService()

    try:
        await storage_service.upload_file(
            path=storage_path,
            content=file_bytes,
            content_type=file.content_type or "application/pdf",
        )
        document = await document_service.create_document(
            user_id=current_user.id,
            title=document_title,
            original_filename=original_filename,
            storage_bucket=settings.supabase_storage_bucket,
            storage_path=storage_path,
            mime_type=file.content_type or "application/pdf",
            file_size=len(file_bytes),
            checksum=checksum,
        )
    except Exception as exc:
        try:
            await storage_service.delete_file(path=storage_path)
        except Exception:
            logger.exception(
                "document.upload_cleanup_failed",
                user_id=current_user.id,
                storage_path=storage_path,
            )
        logger.exception(
            "document.upload_failed",
            user_id=current_user.id,
            filename=original_filename,
            error=str(exc),
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to upload document",
        ) from exc

    background_tasks.add_task(
        document_ingestion_service.process_document,
        document_id=document.id,
        file_bytes=file_bytes,
    )

    logger.info(
        "document.upload_accepted",
        document_id=document.id,
        user_id=current_user.id,
        storage_path=document.storage_path,
    )
    return DocumentUploadResponse.model_validate(document)
