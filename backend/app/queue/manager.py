from __future__ import annotations

import hashlib
import math
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import Settings
from app.db.models import (
    JobEventRecord,
    JobRecord,
    PublicSourceCache,
    SourceChunk,
    SourceRecord,
)
from app.domain.errors import ErrorCode, SamjhoDomainError
from app.domain.schemas import (
    ALLOWED_TRANSITIONS,
    JobEventDTO,
    JobResponse,
    JobStatus,
)
from app.ingestion.chunker import ChunkPayload


def _as_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def compute_idempotency_key(
    *,
    canonical_url: str,
    output_profile: str,
    language: str,
    prompt_version: str,
) -> str:
    raw = f"{canonical_url.strip()}|{output_profile.strip()}|{language.strip().lower()}|{prompt_version.strip()}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def compute_backoff_seconds(attempt: int, *, base_seconds: float, max_seconds: float) -> float:
    return min(max_seconds, base_seconds * (2 ** max(0, attempt - 1)))


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


class JobQueueService:
    """Formal PostgreSQL-backed job state machine with idempotency, leases, retries & cache."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def _append_event(
        self,
        db: Session,
        *,
        job_id: str,
        status: JobStatus,
        progress_pct: int,
        message: str,
        error_code: str | None = None,
    ) -> int:
        current_max = db.scalar(
            select(func.max(JobEventRecord.seq)).where(JobEventRecord.job_id == job_id)
        )
        next_seq = int(current_max or 0) + 1
        db.add(
            JobEventRecord(
                job_id=job_id,
                seq=next_seq,
                status=status.value,
                progress_pct=progress_pct,
                message=message,
                error_code=error_code,
            )
        )
        return next_seq

    def get_cache_entry(self, db: Session, cache_key: str) -> PublicSourceCache | None:
        entry = db.get(PublicSourceCache, cache_key)
        if entry is None:
            return None
        expires_at = _as_utc(entry.expires_at)
        if expires_at is not None and expires_at <= datetime.now(UTC):
            db.delete(entry)
            db.commit()
            return None
        return entry

    def store_cache_entry(
        self,
        db: Session,
        *,
        cache_key: str,
        canonical_url: str,
        source_type: str,
        output_profile: str,
        language: str,
        prompt_version: str,
        source_id: str,
        license_name: str,
        result_json: dict[str, object],
    ) -> None:
        now = datetime.now(UTC)
        expires_at = now + timedelta(seconds=self.settings.public_cache_ttl_seconds)
        existing = db.get(PublicSourceCache, cache_key)
        if existing:
            existing.result_json = result_json
            existing.source_id = source_id
            existing.license = license_name
            existing.fetched_at = now
            existing.expires_at = expires_at
        else:
            db.add(
                PublicSourceCache(
                    cache_key=cache_key,
                    canonical_url=canonical_url,
                    source_type=source_type,
                    output_profile=output_profile,
                    language=language,
                    prompt_version=prompt_version,
                    source_id=source_id,
                    license=license_name,
                    result_json=result_json,
                    fetched_at=now,
                    expires_at=expires_at,
                )
            )
        db.commit()

    def create_or_get_job(
        self,
        db: Session,
        *,
        canonical_url: str,
        source_type: str,
        output_profile: str,
        language: str,
        note_style: str,
        idempotency_key: str | None = None,
        owner_id: str = "public",
        source_id: str | None = None,
    ) -> tuple[JobRecord, bool]:
        """Return (job, created_new). Serves cached public results idempotently."""
        key = idempotency_key or compute_idempotency_key(
            canonical_url=canonical_url,
            output_profile=output_profile,
            language=language,
            prompt_version=self.settings.prompt_version,
        )

        existing = db.scalar(select(JobRecord).where(JobRecord.idempotency_key == key))
        if existing is not None:
            return existing, False

        now = datetime.now(UTC)
        cached = self.get_cache_entry(db, key) if source_id is None else None
        if cached is not None:
            job = JobRecord(
                id=str(uuid.uuid4()),
                owner_id=owner_id,
                idempotency_key=key,
                source_id=cached.source_id,
                canonical_url=canonical_url,
                source_type=source_type,
                output_profile=output_profile,
                language=language,
                note_style=note_style,
                prompt_version=self.settings.prompt_version,
                status=JobStatus.COMPLETED.value,
                progress_pct=100,
                stage_message="Served from verified public source cache.",
                result_json=cached.result_json,
                cache_hit=True,
                attempts=0,
                max_attempts=self.settings.job_max_attempts,
                deadline_at=now + timedelta(seconds=self.settings.job_wall_clock_timeout_seconds),
            )
            db.add(job)
            self._append_event(
                db,
                job_id=job.id,
                status=JobStatus.COMPLETED,
                progress_pct=100,
                message="Served from verified public source cache.",
            )
            db.commit()
            db.refresh(job)
            return job, True

        job = JobRecord(
            id=str(uuid.uuid4()),
            owner_id=owner_id,
            idempotency_key=key,
            source_id=source_id,
            canonical_url=canonical_url,
            source_type=source_type,
            output_profile=output_profile,
            language=language,
            note_style=note_style,
            prompt_version=self.settings.prompt_version,
            status=JobStatus.QUEUED.value,
            progress_pct=0,
            stage_message="Queued for processing.",
            attempts=0,
            max_attempts=self.settings.job_max_attempts,
            deadline_at=now + timedelta(seconds=self.settings.job_wall_clock_timeout_seconds),
        )
        db.add(job)
        self._append_event(
            db,
            job_id=job.id,
            status=JobStatus.QUEUED,
            progress_pct=0,
            message="Queued for processing.",
        )
        db.commit()
        db.refresh(job)
        return job, True

    def transition(
        self,
        db: Session,
        job_id: str,
        target: JobStatus,
        *,
        progress_pct: int,
        message: str,
        error_code: str | None = None,
        error_message: str | None = None,
        error_hint: str | None = None,
        retryable: bool = False,
        source_id: str | None = None,
        result_json: dict[str, object] | None = None,
        dead_letter_reason: str | None = None,
    ) -> JobRecord:
        job = db.get(JobRecord, job_id)
        if job is None:
            raise SamjhoDomainError(
                ErrorCode.JOB_NOT_FOUND,
                f"Job '{job_id}' not found.",
                retryable=False,
                http_status=404,
            )

        current = JobStatus(job.status)
        if target != current and target not in ALLOWED_TRANSITIONS[current]:
            raise SamjhoDomainError(
                ErrorCode.INVALID_STATE_TRANSITION,
                f"Invalid job transition from {current.value} to {target.value}.",
                retryable=False,
                http_status=409,
            )

        job.status = target.value
        job.progress_pct = max(0, min(100, progress_pct))
        job.stage_message = message
        job.error_code = error_code
        job.error_message = error_message
        job.error_hint = error_hint
        job.retryable = retryable
        if source_id is not None:
            job.source_id = source_id
        if result_json is not None:
            job.result_json = result_json
        if dead_letter_reason is not None:
            job.dead_lettered = True
            job.dead_letter_reason = dead_letter_reason
        if target in {JobStatus.COMPLETED, JobStatus.FAILED, JobStatus.NEEDS_USER_TRANSCRIPT}:
            job.lease_owner = None
            job.lease_expires_at = None
        job.updated_at = datetime.now(UTC)

        self._append_event(
            db,
            job_id=job.id,
            status=target,
            progress_pct=job.progress_pct,
            message=message,
            error_code=error_code,
        )
        db.commit()
        db.refresh(job)
        return job

    def claim_next_queued_job(self, db: Session, worker_id: str) -> JobRecord | None:
        """
        Claim the next QUEUED job safely across concurrent workers.
        Uses PostgreSQL `FOR UPDATE SKIP LOCKED` when running on PostgreSQL.
        """
        stmt = (
            select(JobRecord)
            .where(JobRecord.status == JobStatus.QUEUED.value)
            .order_by(JobRecord.created_at.asc())
            .limit(1)
        )
        dialect_name = db.bind.dialect.name if db.bind is not None else ""
        if dialect_name == "postgresql":
            stmt = stmt.with_for_update(skip_locked=True)

        job = db.scalar(stmt)
        if job is None:
            return None
        return self.acquire_lease(db, job.id, worker_id)

    def acquire_lease(self, db: Session, job_id: str, worker_id: str) -> JobRecord | None:
        job = db.get(JobRecord, job_id)
        if job is None:
            return None
        now = datetime.now(UTC)
        if job.status in {JobStatus.COMPLETED.value, JobStatus.NEEDS_USER_TRANSCRIPT.value}:
            return None
        lease_exp = _as_utc(job.lease_expires_at)
        if job.lease_owner and job.lease_owner != worker_id and lease_exp and lease_exp > now:
            return None

        deadline = _as_utc(job.deadline_at)
        if deadline and now > deadline:
            return self.transition(
                db,
                job.id,
                JobStatus.FAILED,
                progress_pct=job.progress_pct,
                message="Job exceeded hard wall-clock timeout.",
                error_code=ErrorCode.JOB_TIMEOUT.value,
                error_message="Processing exceeded maximum allowed wall-clock duration.",
                error_hint="Retry with a shorter lecture or paste a focused transcript.",
                retryable=True,
                dead_letter_reason="wall_clock_timeout",
            )

        job.lease_owner = worker_id
        job.lease_expires_at = now + timedelta(seconds=self.settings.job_lease_seconds)
        job.heartbeat_at = now
        job.attempts += 1
        db.commit()
        db.refresh(job)
        return job

    def heartbeat(self, db: Session, job_id: str, worker_id: str) -> None:
        job = db.get(JobRecord, job_id)
        if job is None or job.lease_owner != worker_id:
            return
        now = datetime.now(UTC)
        job.heartbeat_at = now
        job.lease_expires_at = now + timedelta(seconds=self.settings.job_lease_seconds)
        db.commit()

    def record_retry_or_dead_letter(
        self,
        db: Session,
        job_id: str,
        error: SamjhoDomainError,
    ) -> JobRecord:
        job = db.get(JobRecord, job_id)
        if job is None:
            raise SamjhoDomainError(ErrorCode.JOB_NOT_FOUND, "Job not found.", http_status=404)

        now = datetime.now(UTC)
        if error.code == ErrorCode.TRANSCRIPT_UNAVAILABLE:
            return self.transition(
                db,
                job.id,
                JobStatus.NEEDS_USER_TRANSCRIPT,
                progress_pct=25,
                message=error.message,
                error_code=error.code.value,
                error_message=error.message,
                error_hint=error.hint,
                retryable=True,
            )

        if error.retryable and job.attempts < job.max_attempts:
            delay = compute_backoff_seconds(
                job.attempts,
                base_seconds=self.settings.job_backoff_base_seconds,
                max_seconds=self.settings.job_backoff_max_seconds,
            )
            job.next_retry_at = now + timedelta(seconds=delay)
            job.lease_owner = None
            job.lease_expires_at = None
            db.commit()
            return self.transition(
                db,
                job.id,
                JobStatus.QUEUED,
                progress_pct=job.progress_pct,
                message=f"Retrying in {delay:.1f}s after {error.code.value} (attempt {job.attempts}/{job.max_attempts}).",
                error_code=error.code.value,
                error_message=error.message,
                error_hint=error.hint,
                retryable=True,
            )

        return self.transition(
            db,
            job.id,
            JobStatus.FAILED,
            progress_pct=job.progress_pct,
            message=error.message,
            error_code=error.code.value,
            error_message=error.message,
            error_hint=error.hint,
            retryable=error.retryable,
            dead_letter_reason=f"exhausted_retries:{error.code.value}",
        )

    def recover_stale_leases(self, db: Session) -> list[str]:
        """Re-queue or dead-letter jobs whose worker lease expired or exceeded wall-clock deadline."""
        now = datetime.now(UTC)
        active = db.scalars(
            select(JobRecord).where(
                JobRecord.status.not_in(
                    [
                        JobStatus.COMPLETED.value,
                        JobStatus.FAILED.value,
                        JobStatus.NEEDS_USER_TRANSCRIPT.value,
                    ]
                ),
                JobRecord.lease_expires_at.is_not(None),
                JobRecord.lease_expires_at < now,
            )
        ).all()
        recovered: list[str] = []
        for job in active:
            deadline = _as_utc(job.deadline_at)
            if deadline and now > deadline:
                self.transition(
                    db,
                    job.id,
                    JobStatus.FAILED,
                    progress_pct=job.progress_pct,
                    message="Job failed after exceeding wall-clock deadline.",
                    error_code=ErrorCode.JOB_TIMEOUT.value,
                    error_message="Worker timed out before completing this job.",
                    error_hint="Retry the request.",
                    retryable=True,
                    dead_letter_reason="stale_lease_deadline",
                )
            else:
                self.transition(
                    db,
                    job.id,
                    JobStatus.QUEUED,
                    progress_pct=job.progress_pct,
                    message="Recovered from expired worker lease.",
                    error_code=ErrorCode.JOB_TIMEOUT.value,
                    retryable=True,
                )
            recovered.append(job.id)
        return recovered

    def save_source_and_chunks(
        self,
        db: Session,
        *,
        source_id: str,
        source_type: str,
        canonical_url: str,
        external_id: str | None,
        title: str,
        author: str | None,
        duration_seconds: int | None,
        license_name: str,
        attribution: str,
        content_hash: str,
        quality_score: int,
        metadata_json: dict[str, object],
        chunks: list[ChunkPayload],
        embeddings: list[list[float]],
    ) -> SourceRecord:
        existing = db.get(SourceRecord, source_id)
        if existing is None:
            record = SourceRecord(
                id=source_id,
                source_type=source_type,
                canonical_url=canonical_url,
                external_id=external_id,
                title=title,
                author=author,
                duration_seconds=duration_seconds,
                license=license_name,
                attribution=attribution,
                content_hash=content_hash,
                quality_score=quality_score,
                metadata_json=metadata_json,
            )
            db.add(record)
            db.flush()
        else:
            record = existing
            record.title = title
            record.author = author
            record.duration_seconds = duration_seconds
            record.license = license_name
            record.attribution = attribution
            record.content_hash = content_hash
            record.quality_score = quality_score
            record.metadata_json = metadata_json
            db.query(SourceChunk).filter(SourceChunk.source_id == source_id).delete()

        for idx, chunk in enumerate(chunks):
            vec = embeddings[idx] if idx < len(embeddings) else None
            db.add(
                SourceChunk(
                    id=chunk.id,
                    source_id=source_id,
                    chunk_index=chunk.chunk_index,
                    text=chunk.text,
                    start_sec=chunk.start_sec,
                    end_sec=chunk.end_sec,
                    page_num=chunk.page_num,
                    license=chunk.license,
                    fetched_at=chunk.fetched_at,
                    token_count=chunk.token_count,
                    embedding=vec,
                )
            )
        db.commit()
        db.refresh(record)
        return record

    def retrieve_scoped_chunks(
        self,
        db: Session,
        *,
        source_ids: list[str],
        query_embedding: list[float],
        top_k: int = 5,
    ) -> list[SourceChunk]:
        """RAG retrieval strictly scoped to active source_ids (never leaks cross-source chunks)."""
        if not source_ids:
            return []
        rows = db.scalars(
            select(SourceChunk).where(SourceChunk.source_id.in_(source_ids))
        ).all()
        scored = [
            (_cosine_similarity(row.embedding or [], query_embedding), row)
            for row in rows
        ]
        scored.sort(key=lambda item: item[0], reverse=True)
        return [row for _, row in scored[:top_k]]

    def list_events(self, db: Session, job_id: str, *, after_seq: int = 0) -> list[JobEventDTO]:
        rows = db.scalars(
            select(JobEventRecord)
            .where(JobEventRecord.job_id == job_id, JobEventRecord.seq > after_seq)
            .order_by(JobEventRecord.seq.asc())
        ).all()
        return [
            JobEventDTO(
                seq=r.seq,
                status=JobStatus(r.status),
                progress_pct=r.progress_pct,
                message=r.message,
                error_code=r.error_code,
                created_at=r.created_at,
            )
            for r in rows
        ]

    def to_response(self, db: Session, job: JobRecord) -> JobResponse:
        last_seq = db.scalar(
            select(func.max(JobEventRecord.seq)).where(JobEventRecord.job_id == job.id)
        )
        source_meta: dict[str, object] | None = None
        if job.source_id:
            source = db.get(SourceRecord, job.source_id)
            if source is not None:
                source_meta = {
                    "source_id": source.id,
                    "title": source.title,
                    "author": source.author,
                    "duration_seconds": source.duration_seconds,
                    "license": source.license,
                    "fetched_at": source.fetched_at.isoformat(),
                }
        return JobResponse(
            id=job.id,
            idempotency_key=job.idempotency_key,
            status=JobStatus(job.status),
            progress_pct=job.progress_pct,
            stage_message=job.stage_message,
            source_id=job.source_id,
            canonical_url=job.canonical_url,
            source_type=job.source_type,
            output_profile=job.output_profile,
            language=job.language,
            note_style=job.note_style,
            prompt_version=job.prompt_version,
            attempts=job.attempts,
            max_attempts=job.max_attempts,
            dead_lettered=job.dead_lettered,
            cache_hit=job.cache_hit,
            error_code=job.error_code,
            error_message=job.error_message,
            error_hint=job.error_hint,
            retryable=job.retryable,
            source_metadata=source_meta,
            result=job.result_json,
            last_event_seq=int(last_seq or 0),
            created_at=job.created_at,
            updated_at=job.updated_at,
        )
