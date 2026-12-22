from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, File, Form, Request, Response, UploadFile
from fastapi.responses import JSONResponse

from app.db.models import SourceRecord
from app.domain.errors import ErrorCode, SamjhoDomainError
from app.domain.schemas import JobStatus
from app.ingestion.documents import extract_document_segments
from app.queue.manager import compute_idempotency_key
from app.security.auth import get_or_create_guest_session, read_guest_owner_id
from app.security.file_guard import validate_uploaded_bytes

router = APIRouter(prefix="/api/v1/sources", tags=["sources"])


@router.post("/upload")
async def upload_source(
    request: Request,
    response: Response,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),  # noqa: B008
    language: str = Form(default="hinglish"),
    note_style: str = Form(default="feynman"),
    output_profile: str = Form(default="standard"),
):
    """Upload PDF/DOCX/PPTX/TXT/SRT/VTT privately, validate safely, and queue processing."""
    state = request.app.state
    owner_id, _csrf = get_or_create_guest_session(request, response, state.settings)

    filename = Path(file.filename or "upload.txt").name
    raw_bytes = await file.read()
    try:
        validate_uploaded_bytes(
            filename,
            raw_bytes,
            max_upload_mb=state.settings.max_upload_mb,
            max_zip_expansion_ratio=state.settings.max_zip_expansion_ratio,
        )
        # Validate PDF page limit / readability early so bad uploads fail clearly
        ext = Path(filename).suffix.lower()
        extract_document_segments(
            filename,
            raw_bytes,
            max_pdf_pages=state.settings.max_pdf_pages,
        )
    except SamjhoDomainError as err:
        return JSONResponse(status_code=err.http_status, content=err.to_dict())

    storage_key = state.storage.put_bytes(owner_id=owner_id, extension=ext, data=raw_bytes)
    source_id = str(uuid.uuid4())
    source_type = ext.lstrip(".")
    canonical_url = f"upload://{source_id}/{filename}"
    idempotency_key = compute_idempotency_key(
        canonical_url=canonical_url,
        output_profile=output_profile,
        language=language,
        prompt_version=state.settings.prompt_version,
    )

    with state.db.session_factory() as db:
        record = SourceRecord(
            id=source_id,
            owner_id=owner_id,
            storage_key=storage_key,
            source_type=source_type,
            canonical_url=canonical_url,
            title=filename,
            author="Uploaded by student",
            license="private-user-upload",
            attribution=f"Private upload: {filename}",
            content_hash="",
            quality_score=60,
            metadata_json={"filename": filename, "size_bytes": len(raw_bytes)},
        )
        db.add(record)
        db.commit()

        job, created_new = state.queue.create_or_get_job(
            db,
            canonical_url=canonical_url,
            source_type=source_type,
            output_profile=output_profile,
            language=language,
            note_style=note_style,
            idempotency_key=idempotency_key,
            owner_id=owner_id,
            source_id=source_id,
        )
        dto = state.queue.to_response(db, job)

    if created_new and dto.status == JobStatus.QUEUED:
        background_tasks.add_task(state.runner.execute_job, dto.id)
    response.status_code = 202
    return dto


@router.delete("/{source_id}")
async def delete_source(source_id: str, request: Request):
    """Hard-delete a student's private upload (DB rows + chunks + stored file)."""
    state = request.app.state
    owner_id = read_guest_owner_id(request, state.settings)

    with state.db.session_factory() as db:
        source = db.get(SourceRecord, source_id)
        if source is None:
            return JSONResponse(
                status_code=404,
                content=SamjhoDomainError(
                    ErrorCode.JOB_NOT_FOUND,
                    "Source not found.",
                    retryable=False,
                    http_status=404,
                ).to_dict(),
            )
        if source.owner_id != "public" and owner_id != source.owner_id:
            return JSONResponse(
                status_code=403,
                content={
                    "error_code": "FORBIDDEN",
                    "message": "Guests can only delete their own uploaded sources.",
                },
            )
        storage_key = source.storage_key
        db.delete(source)
        db.commit()

    state.storage.delete(storage_key)
    return {"deleted": True, "source_id": source_id}
