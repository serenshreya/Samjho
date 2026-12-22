from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator
from pathlib import Path

from fastapi import (
    APIRouter,
    BackgroundTasks,
    File,
    Form,
    Header,
    Query,
    Request,
    Response,
    UploadFile,
)
from fastapi.responses import JSONResponse, StreamingResponse

from app.db.models import JobRecord
from app.domain.errors import ErrorCode, SamjhoDomainError
from app.domain.schemas import (
    TERMINAL_STATUSES,
    JobCreateRequest,
    JobStatus,
    TranscriptFallbackRequest,
)
from app.security.file_guard import validate_uploaded_bytes
from app.security.ssrf import normalize_and_validate_url

router = APIRouter(prefix="/api/v1/jobs", tags=["jobs"])


def _domain_error_response(err: SamjhoDomainError) -> JSONResponse:
    return JSONResponse(status_code=err.http_status, content=err.to_dict())


@router.post("")
async def create_job(
    payload: JobCreateRequest,
    request: Request,
    response: Response,
    background_tasks: BackgroundTasks,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
):
    state = request.app.state
    resolve_dns: bool = bool(getattr(state, "resolve_dns", True))
    dns_resolver = getattr(state, "dns_resolver", None)

    try:
        normalized = (
            normalize_and_validate_url(
                payload.source_url,
                resolver=dns_resolver,
                resolve_dns=resolve_dns,
            )
            if dns_resolver is not None
            else normalize_and_validate_url(
                payload.source_url,
                resolve_dns=resolve_dns,
            )
        )
    except SamjhoDomainError as err:
        return _domain_error_response(err)

    with state.db.session_factory() as db:
        job, created_new = state.queue.create_or_get_job(
            db,
            canonical_url=normalized.canonical_url,
            source_type=normalized.source_type,
            output_profile=payload.output_profile,
            language=payload.language,
            note_style=payload.note_style,
            idempotency_key=idempotency_key,
        )
        dto = state.queue.to_response(db, job)

    if created_new and dto.status == JobStatus.QUEUED:
        background_tasks.add_task(state.runner.execute_job, dto.id)
        response.status_code = 202
    elif dto.status in {JobStatus.COMPLETED, JobStatus.NEEDS_USER_TRANSCRIPT}:
        response.status_code = 200
    else:
        response.status_code = 202

    return dto


@router.get("/{job_id}")
async def get_job(job_id: str, request: Request):
    state = request.app.state
    with state.db.session_factory() as db:
        job = db.get(JobRecord, job_id)
        if job is None:
            return _domain_error_response(
                SamjhoDomainError(
                    ErrorCode.JOB_NOT_FOUND,
                    f"Job '{job_id}' was not found.",
                    hint="Start a new job from the Home screen.",
                    retryable=False,
                    http_status=404,
                )
            )
        return state.queue.to_response(db, job)


@router.get("/{job_id}/stream")
async def stream_job_events(
    job_id: str,
    request: Request,
    after_seq: int = Query(default=0, ge=0),
    last_event_id: str | None = Header(default=None, alias="Last-Event-ID"),
):
    state = request.app.state
    with state.db.session_factory() as db:
        if db.get(JobRecord, job_id) is None:
            return _domain_error_response(
                SamjhoDomainError(
                    ErrorCode.JOB_NOT_FOUND,
                    f"Job '{job_id}' was not found.",
                    retryable=False,
                    http_status=404,
                )
            )

    start_seq = after_seq
    if last_event_id and last_event_id.strip().isdigit():
        start_seq = max(start_seq, int(last_event_id.strip()))

    accept = request.headers.get("accept", "").lower()
    use_ndjson = "application/x-ndjson" in accept

    async def event_generator() -> AsyncIterator[str]:
        cursor = start_seq
        poll_interval = float(getattr(state, "sse_poll_interval", 0.15))
        max_wait_cycles = int(getattr(state, "sse_max_cycles", 400))

        for _ in range(max_wait_cycles):
            if await request.is_disconnected():
                return

            with state.db.session_factory() as db:
                events = state.queue.list_events(db, job_id, after_seq=cursor)
                job = db.get(JobRecord, job_id)
                current_status = JobStatus(job.status) if job else JobStatus.FAILED

            for ev in events:
                cursor = ev.seq
                body = json.dumps(ev.model_dump(mode="json"))
                if use_ndjson:
                    yield f"{body}\n"
                else:
                    yield f"id: {ev.seq}\nevent: progress\ndata: {body}\n\n"

            if current_status in TERMINAL_STATUSES:
                return

            if not use_ndjson and not events:
                yield ": heartbeat\n\n"

            await asyncio.sleep(poll_interval)

    media_type = "application/x-ndjson" if use_ndjson else "text/event-stream"
    return StreamingResponse(
        event_generator(),
        media_type=media_type,
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/{job_id}/transcript")
async def submit_transcript_fallback(
    job_id: str,
    request: Request,
    response: Response,
    background_tasks: BackgroundTasks,
    file: UploadFile | None = File(default=None),  # noqa: B008
    transcript_text: str | None = Form(default=None),
    fmt: str = Form(default="txt"),
):
    """Accept pasted or uploaded (.txt/.srt/.vtt) transcript for NEEDS_USER_TRANSCRIPT jobs."""
    state = request.app.state
    content_type = request.headers.get("content-type", "").lower()

    parsed_text = ""
    parsed_fmt = fmt.lower().lstrip(".")

    if "application/json" in content_type:
        raw_json = await request.json()
        body = TranscriptFallbackRequest.model_validate(raw_json)
        parsed_text = body.transcript_text
        parsed_fmt = body.format
    elif file is not None:
        raw_bytes = await file.read()
        try:
            validate_uploaded_bytes(
                file.filename or "transcript.txt",
                raw_bytes,
                max_upload_mb=state.settings.max_upload_mb,
                max_zip_expansion_ratio=state.settings.max_zip_expansion_ratio,
            )
        except SamjhoDomainError as err:
            return _domain_error_response(err)
        ext = Path(file.filename or "transcript.txt").suffix.lower().lstrip(".")
        if ext not in {"txt", "srt", "vtt"}:
            return _domain_error_response(
                SamjhoDomainError(
                    ErrorCode.INVALID_FILE_TYPE,
                    f"Transcript fallback accepts .txt, .srt, or .vtt (got '.{ext}').",
                    retryable=True,
                    http_status=400,
                )
            )
        parsed_text = raw_bytes.decode("utf-8")
        parsed_fmt = ext
    elif transcript_text:
        parsed_text = transcript_text
    else:
        return _domain_error_response(
            SamjhoDomainError(
                ErrorCode.TRANSCRIPT_UNAVAILABLE,
                "Please provide transcript text or upload a .txt / .srt / .vtt file.",
                retryable=True,
                http_status=400,
            )
        )

    if len(parsed_text.strip()) < 20:
        return _domain_error_response(
            SamjhoDomainError(
                ErrorCode.TRANSCRIPT_UNAVAILABLE,
                "Transcript text is too short to generate reliable notes.",
                hint="Paste at least a short paragraph (20+ characters) from the lecture.",
                retryable=True,
                http_status=400,
            )
        )

    with state.db.session_factory() as db:
        job = db.get(JobRecord, job_id)
        if job is None:
            return _domain_error_response(
                SamjhoDomainError(
                    ErrorCode.JOB_NOT_FOUND,
                    f"Job '{job_id}' not found.",
                    retryable=False,
                    http_status=404,
                )
            )
        if JobStatus(job.status) != JobStatus.NEEDS_USER_TRANSCRIPT:
            return _domain_error_response(
                SamjhoDomainError(
                    ErrorCode.INVALID_STATE_TRANSITION,
                    f"Job is in state {job.status} and is not waiting for a transcript.",
                    retryable=False,
                    http_status=409,
                )
            )
        updated = state.queue.transition(
            db,
            job_id,
            JobStatus.EXTRACTING,
            progress_pct=30,
            message="Received user-supplied transcript; resuming extraction.",
        )
        dto = state.queue.to_response(db, updated)

    background_tasks.add_task(
        state.runner.execute_job,
        job_id,
        supplied_transcript=(parsed_text, parsed_fmt),
    )
    response.status_code = 202
    return dto


@router.post("/{job_id}/retry")
async def retry_job(
    job_id: str,
    request: Request,
    response: Response,
    background_tasks: BackgroundTasks,
):
    state = request.app.state
    with state.db.session_factory() as db:
        job = db.get(JobRecord, job_id)
        if job is None:
            return _domain_error_response(
                SamjhoDomainError(
                    ErrorCode.JOB_NOT_FOUND,
                    f"Job '{job_id}' not found.",
                    retryable=False,
                    http_status=404,
                )
            )
        if JobStatus(job.status) != JobStatus.FAILED:
            return state.queue.to_response(db, job)

        job.attempts = 0
        job.dead_lettered = False
        job.dead_letter_reason = None
        db.commit()
        updated = state.queue.transition(
            db,
            job_id,
            JobStatus.QUEUED,
            progress_pct=0,
            message="Re-queued for retry.",
        )
        dto = state.queue.to_response(db, updated)

    background_tasks.add_task(state.runner.execute_job, job_id)
    response.status_code = 202
    return dto
