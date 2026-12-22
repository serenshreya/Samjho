from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.db.models import JobRecord, SourceChunk, SourceRecord
from app.domain.errors import SamjhoDomainError
from app.export.exporter import export_study_set_docx, export_study_set_pdf
from app.security.auth import read_guest_owner_id

router = APIRouter(prefix="/api/v1/study-sets", tags=["study-sets"])


class SimplifyRequest(BaseModel):
    text: str = Field(..., min_length=5, max_length=8000)
    language: str = Field(default="hinglish", min_length=2, max_length=32)


class ExportRequest(BaseModel):
    format: str = Field(default="pdf", pattern="^(pdf|docx)$")


def _check_access(job: JobRecord, owner_id: str | None) -> bool:
    return job.owner_id == "public" or (owner_id is not None and owner_id == job.owner_id)


@router.get("/{job_id}")
async def get_study_set(job_id: str, request: Request):
    """Return full study workspace payload (source chunks, metadata, verified notes, citations)."""
    state = request.app.state
    owner_id = read_guest_owner_id(request, state.settings)

    with state.db.session_factory() as db:
        job = db.get(JobRecord, job_id)
        if job is None:
            return JSONResponse(status_code=404, content={"message": "Study set not found."})
        if not _check_access(job, owner_id):
            return JSONResponse(
                status_code=403,
                content={"message": "Guests can access only their own study sets."},
            )
        source_info: dict[str, object] | None = None
        chunks_out: list[dict[str, object]] = []
        if job.source_id:
            source = db.get(SourceRecord, job.source_id)
            if source is not None:
                source_info = {
                    "id": source.id,
                    "title": source.title,
                    "source_type": source.source_type,
                    "canonical_url": source.canonical_url,
                    "author": source.author,
                    "license": source.license,
                    "attribution": source.attribution,
                    "quality_score": source.quality_score,
                    "fetched_at": source.fetched_at.isoformat(),
                }
            rows = db.scalars(
                select(SourceChunk)
                .where(SourceChunk.source_id == job.source_id)
                .order_by(SourceChunk.chunk_index.asc())
                .limit(120)
            ).all()
            chunks_out = [
                {
                    "id": r.id,
                    "chunk_index": r.chunk_index,
                    "text": r.text,
                    "page_num": r.page_num,
                    "start_sec": r.start_sec,
                    "end_sec": r.end_sec,
                }
                for r in rows
            ]

        return {
            "job": state.queue.to_response(db, job).model_dump(mode="json"),
            "source": source_info,
            "chunks": chunks_out,
        }


@router.post("/{job_id}/simplify")
async def simplify_paragraph(job_id: str, body: SimplifyRequest, request: Request):
    """'Samajh nahi aaya' — re-explain a paragraph more simply."""
    state = request.app.state
    owner_id = read_guest_owner_id(request, state.settings)

    with state.db.session_factory() as db:
        job = db.get(JobRecord, job_id)
        if job is None:
            return JSONResponse(status_code=404, content={"message": "Study set not found."})
        if not _check_access(job, owner_id):
            return JSONResponse(status_code=403, content={"message": "Forbidden."})

    try:
        simplified = await state.provider.simplify_paragraph(
            text=body.text,
            language=body.language,
        )
    except SamjhoDomainError as err:
        return JSONResponse(status_code=err.http_status, content=err.to_dict())

    return {"simplified": simplified, "language": body.language}


@router.post("/{job_id}/export")
async def export_study_set(job_id: str, body: ExportRequest, request: Request):
    """Export verified study notes as a real PDF or DOCX file."""
    state = request.app.state
    owner_id = read_guest_owner_id(request, state.settings)

    with state.db.session_factory() as db:
        job = db.get(JobRecord, job_id)
        if job is None or not job.result_json:
            return JSONResponse(
                status_code=404,
                content={"message": "Completed study notes not found for export."},
            )
        if not _check_access(job, owner_id):
            return JSONResponse(status_code=403, content={"message": "Forbidden."})

        result = job.result_json
        attribution = ""
        if job.source_id:
            source = db.get(SourceRecord, job.source_id)
            if source is not None:
                attribution = source.attribution

    title = str(result.get("title") or "Samjho Notes")
    summary = str(result.get("summary") or "")
    claims = list(result.get("claims") or [])
    revision_points = list(result.get("revision_points") or [])
    flashcards = list(result.get("flashcards") or [])
    unverified = [str(x) for x in (result.get("unverified_claims") or [])]

    safe_slug = "".join(ch if ch.isalnum() else "-" for ch in title.lower()).strip("-")[:48] or "samjho-notes"

    if body.format == "docx":
        payload = export_study_set_docx(
            title=title,
            summary=summary,
            claims=claims,
            revision_points=revision_points,
            flashcards=flashcards,
            attribution=attribution,
            unverified_claims=unverified,
        )
        return Response(
            content=payload,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={"Content-Disposition": f'attachment; filename="{safe_slug}.docx"'},
        )

    payload = export_study_set_pdf(
        title=title,
        summary=summary,
        claims=claims,
        revision_points=revision_points,
        flashcards=flashcards,
        attribution=attribution,
        unverified_claims=unverified,
    )
    return Response(
        content=payload,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{safe_slug}.pdf"'},
    )
