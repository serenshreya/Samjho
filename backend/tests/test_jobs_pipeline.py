from __future__ import annotations

import asyncio
import json
from datetime import UTC, datetime, timedelta

import httpx
from fastapi.testclient import TestClient

from app.ai.provider import LLMProvider
from app.config import Settings
from app.db.models import JobRecord
from app.db.session import Database
from app.domain.errors import ErrorCode, SamjhoDomainError
from app.domain.schemas import (
    CitationRef,
    GroundedClaim,
    JobStatus,
    StudyOutputSchema,
)
from app.ingestion.chunker import ChunkPayload
from app.ingestion.youtube import YouTubeIngestionClient
from app.main import create_app


class FakeLLMProvider(LLMProvider):
    def __init__(
        self,
        *,
        supports_url: bool = False,
        fail_error: SamjhoDomainError | None = None,
        delay_seconds: float = 0.0,
    ) -> None:
        self._supports_url = supports_url
        self.fail_error = fail_error
        self.delay_seconds = delay_seconds
        self.generate_calls = 0

    @property
    def name(self) -> str:
        return "fake-llm"

    @property
    def supports_youtube_url(self) -> bool:
        return self._supports_url

    async def extract_video_transcript(self, *, canonical_url: str, language: str) -> str | None:
        return None

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [[1.0, 0.2 * (i + 1), 0.5] for i, _ in enumerate(texts)]

    async def generate_study_output(
        self,
        *,
        source_title: str,
        chunks: list[ChunkPayload],
        language: str,
        note_style: str,
        output_profile: str,
    ) -> StudyOutputSchema:
        self.generate_calls += 1
        if self.delay_seconds > 0:
            await asyncio.sleep(self.delay_seconds)
        if self.fail_error is not None:
            raise self.fail_error
        first = chunks[0]
        return StudyOutputSchema(
            title=f"Notes: {source_title}",
            summary=f"Grounded summary in {language} using {note_style}.",
            claims=[
                GroundedClaim(
                    text="Verified fact grounded in first chunk.",
                    citations=[
                        CitationRef(
                            chunk_id=first.id,
                            chunk_index=first.chunk_index,
                            start_sec=first.start_sec,
                            end_sec=first.end_sec,
                            quote=first.text[:80],
                        )
                    ],
                ),
                GroundedClaim(text="Uncited claim should be stripped.", citations=[]),
            ],
            revision_points=[],
            flowchart_mermaid="flowchart TD\n  A[Start] --> B[End]",
            flashcards=[],
            questions=[],
        )


def _mock_youtube_client(*, with_captions: bool) -> YouTubeIngestionClient:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/videos"):
            return httpx.Response(
                200,
                json={
                    "items": [
                        {
                            "snippet": {"title": "OSI Deep Dive", "channelTitle": "CS India"},
                            "contentDetails": {"duration": "PT10M"},
                            "status": {"privacyStatus": "public", "license": "youtube"},
                        }
                    ]
                },
            )
        if request.url.path.endswith("/captions"):
            items = [{"id": "track-1"}] if with_captions else []
            return httpx.Response(200, json={"items": items})
        return httpx.Response(404)

    async def caption_fetcher(_video_id: str, _track_id: str) -> tuple[str, str]:
        return (
            "1\n00:00:00,000 --> 00:00:15,000\nOSI Layer 7 validates input and blocks SSRF.\n",
            "srt",
        )

    return YouTubeIngestionClient(
        api_key="yt-test-key",
        http_client=httpx.AsyncClient(transport=httpx.MockTransport(handler)),
        caption_fetcher=caption_fetcher if with_captions else None,
        enable_provider_url_mode=False,
    )


def _build_test_app(
    tmp_path,
    *,
    with_captions: bool = True,
    provider: FakeLLMProvider | None = None,
    timeout_seconds: float = 120.0,
    max_attempts: int = 2,
):
    db_file = tmp_path / "test_samjho.db"
    settings = Settings(
        database_url=f"sqlite:///{db_file.as_posix()}",
        job_wall_clock_timeout_seconds=timeout_seconds,
        job_max_attempts=max_attempts,
        job_backoff_base_seconds=0.05,
        job_lease_seconds=10,
    )
    db = Database(settings.database_url)
    fake_llm = provider or FakeLLMProvider()
    yt = _mock_youtube_client(with_captions=with_captions)
    app = create_app(
        settings=settings,
        database=db,
        provider=fake_llm,
        youtube_client=yt,
        resolve_dns=True,
        dns_resolver=lambda _host: ["93.184.216.34"],
    )
    app.state.sse_poll_interval = 0.02
    app.state.sse_max_cycles = 20
    return app, fake_llm


def test_full_pipeline_idempotency_and_cache_hit(tmp_path) -> None:
    app, fake_llm = _build_test_app(tmp_path, with_captions=True)
    client = TestClient(app)

    create_resp = client.post(
        "/api/v1/jobs",
        json={
            "source_url": "https://youtu.be/dQw4w9WgXcQ?list=PL123",
            "language": "hinglish",
            "note_style": "feynman",
            "output_profile": "standard",
        },
    )
    assert create_resp.status_code == 202
    job_id = create_resp.json()["id"]
    assert create_resp.json()["canonical_url"] == "https://www.youtube.com/watch?v=dQw4w9WgXcQ"

    poll = client.get(f"/api/v1/jobs/{job_id}")
    assert poll.status_code == 200
    body = poll.json()
    assert body["status"] == JobStatus.COMPLETED.value
    assert body["progress_pct"] == 100
    assert len(body["result"]["claims"]) == 1
    assert body["result"]["verification_flagged_count"] == 1
    assert fake_llm.generate_calls == 1

    # Duplicate submit returns same idempotent job (no duplicate LLM call!)
    dup = client.post(
        "/api/v1/jobs",
        json={
            "source_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            "language": "hinglish",
            "note_style": "feynman",
            "output_profile": "standard",
        },
    )
    assert dup.status_code == 200
    assert dup.json()["id"] == job_id
    assert fake_llm.generate_calls == 1


def test_transcript_unavailable_fallback_preserves_url_and_resumes_to_completed(tmp_path) -> None:
    app, _fake_llm = _build_test_app(tmp_path, with_captions=False)
    client = TestClient(app)

    create_resp = client.post(
        "/api/v1/jobs",
        json={
            "source_url": "https://www.youtube.com/shorts/abcDEF12345",
            "language": "hinglish",
            "note_style": "cornell",
        },
    )
    assert create_resp.status_code == 202
    job_id = create_resp.json()["id"]

    waiting = client.get(f"/api/v1/jobs/{job_id}").json()
    assert waiting["status"] == JobStatus.NEEDS_USER_TRANSCRIPT.value
    assert waiting["error_code"] == ErrorCode.TRANSCRIPT_UNAVAILABLE.value
    assert waiting["canonical_url"] == "https://www.youtube.com/watch?v=abcDEF12345"
    assert waiting["language"] == "hinglish"
    assert waiting["source_metadata"]["title"] == "OSI Deep Dive"

    # Submit SRT transcript fallback -> transitions back through EXTRACTING -> COMPLETED
    srt_text = (
        "1\n00:00:05,000 --> 00:00:25,000\n"
        "In this lecture we cover DNS rebinding protection and Layer 7 security controls.\n"
    )
    fb = client.post(
        f"/api/v1/jobs/{job_id}/transcript",
        json={"transcript_text": srt_text, "format": "srt"},
    )
    assert fb.status_code == 202

    done = client.get(f"/api/v1/jobs/{job_id}").json()
    assert done["status"] == JobStatus.COMPLETED.value
    assert done["result"]["claims"][0]["citations"][0]["start_sec"] == 5.0


def test_sse_stream_and_last_event_id_reconnect(tmp_path) -> None:
    app, _fake_llm = _build_test_app(tmp_path, with_captions=True)
    client = TestClient(app)

    job_id = client.post(
        "/api/v1/jobs",
        json={"source_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ"},
    ).json()["id"]

    # Full SSE stream
    full_stream = client.get(f"/api/v1/jobs/{job_id}/stream")
    assert full_stream.status_code == 200
    assert "text/event-stream" in full_stream.headers["content-type"]
    events_seen = [
        json.loads(line.removeprefix("data: "))
        for line in full_stream.text.splitlines()
        if line.startswith("data: ")
    ]
    assert events_seen[0]["status"] == JobStatus.QUEUED.value
    assert events_seen[-1]["status"] == JobStatus.COMPLETED.value
    mid_seq = events_seen[2]["seq"]

    # Reconnect with Last-Event-ID replays ONLY subsequent events
    replayed = client.get(
        f"/api/v1/jobs/{job_id}/stream",
        headers={"Last-Event-ID": str(mid_seq)},
    )
    replay_events = [
        json.loads(line.removeprefix("data: "))
        for line in replayed.text.splitlines()
        if line.startswith("data: ")
    ]
    assert all(ev["seq"] > mid_seq for ev in replay_events)
    assert replay_events[-1]["status"] == JobStatus.COMPLETED.value


def test_source_id_scoped_rag_retrieval_never_leaks_other_source(tmp_path) -> None:
    app, _fake_llm = _build_test_app(tmp_path, with_captions=True)
    now = datetime.now(UTC)

    with app.state.db.session_factory() as db:
        app.state.queue.save_source_and_chunks(
            db,
            source_id="src-alpha",
            source_type="youtube",
            canonical_url="https://www.youtube.com/watch?v=AAAAAAAAAAA",
            external_id="AAAAAAAAAAA",
            title="Alpha",
            author="A",
            duration_seconds=60,
            license_name="cc-by",
            attribution="A",
            content_hash="hash-a",
            quality_score=80,
            metadata_json={},
            chunks=[
                ChunkPayload(
                    id="chunk-a1",
                    source_id="src-alpha",
                    chunk_index=0,
                    text="Alpha secret fact",
                    start_sec=0.0,
                    end_sec=10.0,
                    page_num=None,
                    license="cc-by",
                    fetched_at=now,
                    token_count=10,
                )
            ],
            embeddings=[[1.0, 0.0, 0.0]],
        )
        app.state.queue.save_source_and_chunks(
            db,
            source_id="src-beta",
            source_type="youtube",
            canonical_url="https://www.youtube.com/watch?v=BBBBBBBBBBB",
            external_id="BBBBBBBBBBB",
            title="Beta",
            author="B",
            duration_seconds=60,
            license_name="cc-by",
            attribution="B",
            content_hash="hash-b",
            quality_score=80,
            metadata_json={},
            chunks=[
                ChunkPayload(
                    id="chunk-b1",
                    source_id="src-beta",
                    chunk_index=0,
                    text="Beta unrelated fact",
                    start_sec=0.0,
                    end_sec=10.0,
                    page_num=None,
                    license="cc-by",
                    fetched_at=now,
                    token_count=10,
                )
            ],
            embeddings=[[1.0, 0.0, 0.0]],  # Identical vector!
        )

        hits = app.state.queue.retrieve_scoped_chunks(
            db,
            source_ids=["src-alpha"],
            query_embedding=[1.0, 0.0, 0.0],
            top_k=5,
        )
        assert [c.id for c in hits] == ["chunk-a1"]


def test_timeout_recovery_and_dead_letter_capture(tmp_path) -> None:
    slow_llm = FakeLLMProvider(delay_seconds=0.4)
    app, _ = _build_test_app(
        tmp_path,
        with_captions=True,
        provider=slow_llm,
        timeout_seconds=0.05,  # type: ignore[arg-type]
        max_attempts=1,
    )
    client = TestClient(app)

    job_id = client.post(
        "/api/v1/jobs",
        json={"source_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ"},
    ).json()["id"]

    failed = client.get(f"/api/v1/jobs/{job_id}").json()
    assert failed["status"] == JobStatus.FAILED.value
    assert failed["error_code"] == ErrorCode.JOB_TIMEOUT.value
    assert failed["dead_lettered"] is True
    assert failed["retryable"] is True

    # Simulate stale lease recovery directly on a stuck RUNNING job
    with app.state.db.session_factory() as db:
        job = db.get(JobRecord, job_id)
        assert job is not None
        job.status = JobStatus.EXTRACTING.value
        job.lease_owner = "crashed-worker"
        job.lease_expires_at = datetime.now(UTC) - timedelta(seconds=30)
        job.deadline_at = datetime.now(UTC) + timedelta(seconds=60)
        db.commit()
        recovered = app.state.queue.recover_stale_leases(db)
        assert job_id in recovered
        refreshed = db.get(JobRecord, job_id)
        assert refreshed is not None
        assert refreshed.status == JobStatus.QUEUED.value
