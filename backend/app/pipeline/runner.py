from __future__ import annotations

import asyncio
import uuid
from datetime import UTC, datetime

from app.ai.provider import LLMProvider
from app.ai.verifier import verify_study_output
from app.config import Settings
from app.db.models import JobRecord, SourceRecord
from app.db.session import Database
from app.domain.errors import ErrorCode, SamjhoDomainError
from app.domain.schemas import JobStatus
from app.ingestion.chunker import chunk_segments, compute_content_hash
from app.ingestion.documents import extract_document_segments, score_source_quality
from app.ingestion.transcripts import TranscriptSegment, parse_transcript
from app.ingestion.wikipedia import WikipediaClient
from app.ingestion.youtube import YouTubeIngestionClient
from app.queue.manager import JobQueueService
from app.storage.adapter import LocalPrivateStorage


class StudyPipelineRunner:
    """Runs the formal state-machine pipeline with wall-clock timeout and source grounding."""

    def __init__(
        self,
        *,
        db: Database,
        settings: Settings,
        queue: JobQueueService,
        youtube_client: YouTubeIngestionClient,
        provider: LLMProvider,
        wikipedia_client: WikipediaClient | None = None,
        storage: LocalPrivateStorage | None = None,
        worker_id: str = "samjho-worker-1",
    ) -> None:
        self.db = db
        self.settings = settings
        self.queue = queue
        self.youtube_client = youtube_client
        self.provider = provider
        self.wikipedia_client = wikipedia_client
        self.storage = storage
        self.worker_id = worker_id

    async def execute_job(
        self,
        job_id: str,
        *,
        supplied_transcript: tuple[str, str] | None = None,
    ) -> None:
        with self.db.session_factory() as db:
            job = self.queue.acquire_lease(db, job_id, self.worker_id)
            if job is None or JobStatus(job.status) in {
                JobStatus.COMPLETED,
                JobStatus.FAILED,
                JobStatus.NEEDS_USER_TRANSCRIPT,
            }:
                return
            source_type = job.source_type
            canonical_url = job.canonical_url
            language = job.language
            note_style = job.note_style
            output_profile = job.output_profile
            idempotency_key = job.idempotency_key
            existing_source_id = job.source_id
            current_status = JobStatus(job.status)

        try:
            await asyncio.wait_for(
                self._run_stages(
                    job_id=job_id,
                    current_status=current_status,
                    source_type=source_type,
                    canonical_url=canonical_url,
                    language=language,
                    note_style=note_style,
                    output_profile=output_profile,
                    idempotency_key=idempotency_key,
                    existing_source_id=existing_source_id,
                    supplied_transcript=supplied_transcript,
                ),
                timeout=self.settings.job_wall_clock_timeout_seconds,
            )
        except TimeoutError:
            with self.db.session_factory() as db:
                self.queue.record_retry_or_dead_letter(
                    db,
                    job_id,
                    SamjhoDomainError(
                        ErrorCode.JOB_TIMEOUT,
                        "Processing timed out before finishing.",
                        hint="Retry or paste a shorter transcript section.",
                        retryable=True,
                        http_status=504,
                    ),
                )
        except SamjhoDomainError as exc:
            with self.db.session_factory() as db:
                self.queue.record_retry_or_dead_letter(db, job_id, exc)
        except Exception as exc:  # noqa: BLE001 - worker boundary converts unexpected failures into retryable job state
            with self.db.session_factory() as db:
                self.queue.record_retry_or_dead_letter(
                    db,
                    job_id,
                    SamjhoDomainError(
                        ErrorCode.PROVIDER_TIMEOUT,
                        f"Unexpected processing failure: {type(exc).__name__}.",
                        hint="Retry — your link and language are safely saved.",
                        retryable=True,
                        http_status=500,
                    ),
                )

    async def _run_stages(
        self,
        *,
        job_id: str,
        current_status: JobStatus,
        source_type: str,
        canonical_url: str,
        language: str,
        note_style: str,
        output_profile: str,
        idempotency_key: str,
        existing_source_id: str | None,
        supplied_transcript: tuple[str, str] | None,
    ) -> None:
        source_id = existing_source_id or str(uuid.uuid4())
        fetched_at = datetime.now(UTC)

        # VALIDATING
        if current_status == JobStatus.QUEUED:
            with self.db.session_factory() as db:
                self.queue.transition(
                    db,
                    job_id,
                    JobStatus.VALIDATING,
                    progress_pct=10,
                    message="Validating source URL and security constraints.",
                )
                self.queue.heartbeat(db, job_id, self.worker_id)

        # EXTRACTING
        with self.db.session_factory() as db:
            job_row = db.get(JobRecord, job_id)
            if job_row and JobStatus(job_row.status) != JobStatus.EXTRACTING:
                self.queue.transition(
                    db,
                    job_id,
                    JobStatus.EXTRACTING,
                    progress_pct=25,
                    message="Extracting source metadata and text.",
                )
            self.queue.heartbeat(db, job_id, self.worker_id)

        segments: list[TranscriptSegment]
        title = canonical_url
        author: str | None = None
        duration_seconds: int | None = None
        license_name = "user-supplied"
        attribution = canonical_url
        metadata_json: dict[str, object] = {}
        external_id: str | None = None

        if supplied_transcript is not None:
            raw_text, fmt = supplied_transcript
            segments = parse_transcript(raw_text, fmt=fmt)
            if not segments:
                raise SamjhoDomainError(
                    ErrorCode.TRANSCRIPT_UNAVAILABLE,
                    "Supplied transcript text contained no readable content.",
                    hint="Paste at least a few sentences of lecture text and retry.",
                    retryable=True,
                    http_status=400,
                )
            with self.db.session_factory() as db:
                prev_source = db.get(SourceRecord, source_id)
                if prev_source is not None:
                    title = prev_source.title
                    author = prev_source.author
                    duration_seconds = prev_source.duration_seconds
                    license_name = prev_source.license
                    external_id = prev_source.external_id
                    metadata_json = dict(prev_source.metadata_json or {})
                metadata_json["extraction_method"] = f"user_transcript:{fmt}"
        elif source_type == "youtube":
            video_id = canonical_url.split("v=")[-1].split("&")[0]
            external_id = video_id
            # Save metadata even if transcript extraction transitions to NEEDS_USER_TRANSCRIPT
            meta = await self.youtube_client.fetch_metadata(video_id, canonical_url)
            title = meta.title
            author = meta.channel_title
            duration_seconds = meta.duration_seconds
            license_name = meta.license
            attribution = f"{meta.channel_title} — {canonical_url}"
            metadata_json = meta.to_dict()
            with self.db.session_factory() as db:
                self.queue.save_source_and_chunks(
                    db,
                    source_id=source_id,
                    source_type=source_type,
                    canonical_url=canonical_url,
                    external_id=external_id,
                    title=title,
                    author=author,
                    duration_seconds=duration_seconds,
                    license_name=license_name,
                    attribution=attribution,
                    content_hash="",
                    quality_score=50,
                    metadata_json=metadata_json,
                    chunks=[],
                    embeddings=[],
                )
                job_row = db.get(JobRecord, job_id)
                if job_row:
                    job_row.source_id = source_id
                    db.commit()

            extracted = await self.youtube_client.extract(
                video_id=video_id,
                canonical_url=canonical_url,
                language=language,
                provider=self.provider,
            )
            segments = extracted.segments
            metadata_json["extraction_method"] = extracted.extraction_method
        elif source_type == "wikipedia":
            if self.wikipedia_client is None:
                raise SamjhoDomainError(
                    ErrorCode.UNSUPPORTED_SOURCE,
                    "Wikipedia client is not configured.",
                    retryable=False,
                    http_status=500,
                )
            article = await self.wikipedia_client.fetch_article(canonical_url)
            title = article.title
            author = "Wikipedia contributors"
            license_name = article.license
            attribution = article.attribution
            segments = article.segments
            metadata_json = {"extraction_method": "wikipedia_mediawiki_api", "canonical_url": article.canonical_url}
        elif source_type in {"pdf", "docx", "pptx", "txt", "srt", "vtt"}:
            with self.db.session_factory() as db:
                src = db.get(SourceRecord, source_id)
                if src is None or not src.storage_key or self.storage is None:
                    raise SamjhoDomainError(
                        ErrorCode.JOB_NOT_FOUND,
                        "Uploaded source file could not be loaded from private storage.",
                        retryable=False,
                        http_status=404,
                    )
                title = src.title
                author = src.author
                license_name = src.license
                attribution = src.attribution
                storage_key = src.storage_key
                metadata_json = dict(src.metadata_json or {})
            raw_bytes = self.storage.get_bytes(storage_key)
            if raw_bytes is None:
                raise SamjhoDomainError(
                    ErrorCode.JOB_NOT_FOUND,
                    "Stored file is missing or was deleted.",
                    retryable=False,
                    http_status=404,
                )
            segments, page_count = extract_document_segments(
                title,
                raw_bytes,
                max_pdf_pages=self.settings.max_pdf_pages,
            )
            metadata_json["page_count"] = page_count
            metadata_json["extraction_method"] = f"document_parser:{source_type}"
        else:
            raise SamjhoDomainError(
                ErrorCode.UNSUPPORTED_SOURCE,
                f"Automated extractor for '{source_type}' is not enabled yet.",
                hint="Upload a PDF/DOCX/PPTX/TXT/SRT/VTT file, or paste a Wikipedia or public YouTube link.",
                retryable=False,
                http_status=400,
            )

        # CHUNKING
        with self.db.session_factory() as db:
            self.queue.transition(
                db,
                job_id,
                JobStatus.CHUNKING,
                progress_pct=45,
                message="Chunking source with timestamp/page citations.",
            )
            self.queue.heartbeat(db, job_id, self.worker_id)

        chunks = chunk_segments(
            source_id,
            segments,
            license_name=license_name,
            fetched_at=fetched_at,
        )
        content_hash = compute_content_hash(segments)

        # EMBEDDING
        with self.db.session_factory() as db:
            self.queue.transition(
                db,
                job_id,
                JobStatus.EMBEDDING,
                progress_pct=62,
                message=f"Embedding {len(chunks)} source chunks.",
            )
            self.queue.heartbeat(db, job_id, self.worker_id)

        embeddings = await self.provider.embed_texts([c.text for c in chunks])
        with self.db.session_factory() as db:
            self.queue.save_source_and_chunks(
                db,
                source_id=source_id,
                source_type=source_type,
                canonical_url=canonical_url,
                external_id=external_id,
                title=title,
                author=author,
                duration_seconds=duration_seconds,
                license_name=license_name,
                attribution=attribution,
                content_hash=content_hash,
                quality_score=score_source_quality(segments, source_type=source_type),
                metadata_json=metadata_json,
                chunks=chunks,
                embeddings=embeddings,
            )

        # GENERATING
        with self.db.session_factory() as db:
            self.queue.transition(
                db,
                job_id,
                JobStatus.GENERATING,
                progress_pct=78,
                message="Generating structured notes with citation requirements.",
            )
            self.queue.heartbeat(db, job_id, self.worker_id)

        raw_output = await self.provider.generate_study_output(
            source_title=title,
            chunks=chunks,
            language=language,
            note_style=note_style,
            output_profile=output_profile,
        )

        # VERIFYING
        with self.db.session_factory() as db:
            self.queue.transition(
                db,
                job_id,
                JobStatus.VERIFYING,
                progress_pct=92,
                message="Verifying claims against stored source chunks.",
            )
            self.queue.heartbeat(db, job_id, self.worker_id)

        verified = verify_study_output(
            source_id=source_id,
            raw_output=raw_output,
            source_chunks=chunks,
        )
        result_payload = verified.model_dump(mode="json")

        # COMPLETED + cache public sources
        with self.db.session_factory() as db:
            self.queue.transition(
                db,
                job_id,
                JobStatus.COMPLETED,
                progress_pct=100,
                message="Notes verified and ready.",
                source_id=source_id,
                result_json=result_payload,
            )
            if supplied_transcript is None and source_type not in {"pdf", "docx", "pptx", "txt", "srt", "vtt"}:
                self.queue.store_cache_entry(
                    db,
                    cache_key=idempotency_key,
                    canonical_url=canonical_url,
                    source_type=source_type,
                    output_profile=output_profile,
                    language=language,
                    prompt_version=self.settings.prompt_version,
                    source_id=source_id,
                    license_name=license_name,
                    result_json=result_payload,
                )
