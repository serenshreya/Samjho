from __future__ import annotations

import json
from datetime import UTC, datetime

import httpx
import pytest

from app.ai.gemini_provider import GeminiProvider
from app.ai.verifier import verify_study_output
from app.domain.errors import ErrorCode, SamjhoDomainError
from app.domain.schemas import (
    CitationRef,
    FlashcardOutput,
    GroundedClaim,
    QuestionOutput,
    StudyOutputSchema,
)
from app.ingestion.chunker import ChunkPayload
from app.ingestion.youtube import YouTubeIngestionClient


def _sample_chunk(chunk_id: str = "c1", source_id: str = "s1", idx: int = 0) -> ChunkPayload:
    return ChunkPayload(
        id=chunk_id,
        source_id=source_id,
        chunk_index=idx,
        text="TCP provides reliable ordered delivery at OSI Layer 4.",
        start_sec=0.0,
        end_sec=30.0,
        page_num=None,
        license="youtube",
        fetched_at=datetime.now(UTC),
        token_count=20,
    )


@pytest.mark.asyncio
async def test_youtube_official_captions_cascade_succeeds() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/videos"):
            return httpx.Response(
                200,
                json={
                    "items": [
                        {
                            "snippet": {"title": "OSI Model Lecture", "channelTitle": "NetLab"},
                            "contentDetails": {"duration": "PT12M30S"},
                            "status": {"privacyStatus": "public", "license": "creativeCommon"},
                        }
                    ]
                },
            )
        if request.url.path.endswith("/captions"):
            return httpx.Response(200, json={"items": [{"id": "cap-en-1"}]})
        return httpx.Response(404)

    async def fake_caption_fetcher(_video_id: str, track_id: str) -> tuple[str, str]:
        assert track_id == "cap-en-1"
        srt = (
            "1\n00:00:00,000 --> 00:00:10,000\nTCP handles reliable delivery at Layer 4.\n"
        )
        return srt, "srt"

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        yt = YouTubeIngestionClient(
            api_key="test-key",
            http_client=client,
            caption_fetcher=fake_caption_fetcher,
        )
        provider = GeminiProvider(api_key="", enable_youtube_url=False)
        res = await yt.extract(
            video_id="dQw4w9WgXcQ",
            canonical_url="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            language="hinglish",
            provider=provider,
        )

    assert res.extraction_method == "official_captions"
    assert res.metadata.duration_seconds == 750
    assert res.metadata.license == "creativeCommon"
    assert res.segments[0].start_sec == 0.0


@pytest.mark.asyncio
async def test_youtube_returns_transcript_unavailable_when_no_captions_or_url_mode() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/videos"):
            return httpx.Response(
                200,
                json={
                    "items": [
                        {
                            "snippet": {"title": "No Captions Video", "channelTitle": "Prof X"},
                            "contentDetails": {"duration": "PT5M"},
                            "status": {"privacyStatus": "public", "license": "youtube"},
                        }
                    ]
                },
            )
        return httpx.Response(403, json={"error": {"message": "Insufficient permissions"}})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        yt = YouTubeIngestionClient(
            api_key="test-key",
            http_client=client,
            enable_provider_url_mode=False,
        )
        provider = GeminiProvider(api_key="gem-key", enable_youtube_url=False)
        with pytest.raises(SamjhoDomainError) as exc:
            await yt.extract(
                video_id="dQw4w9WgXcQ",
                canonical_url="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                language="hinglish",
                provider=provider,
            )
    assert exc.value.code == ErrorCode.TRANSCRIPT_UNAVAILABLE


@pytest.mark.asyncio
async def test_youtube_quota_exceeded_and_timeout_mapping() -> None:
    def quota_handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            403,
            json={"error": {"errors": [{"reason": "quotaExceeded"}]}},
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(quota_handler)) as client:
        yt = YouTubeIngestionClient(api_key="test-key", http_client=client)
        with pytest.raises(SamjhoDomainError) as exc:
            await yt.fetch_metadata("dQw4w9WgXcQ", "https://www.youtube.com/watch?v=dQw4w9WgXcQ")
    assert exc.value.code == ErrorCode.QUOTA_EXCEEDED

    def timeout_handler(_request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out")

    async with httpx.AsyncClient(transport=httpx.MockTransport(timeout_handler)) as client:
        yt = YouTubeIngestionClient(api_key="test-key", http_client=client)
        with pytest.raises(SamjhoDomainError) as exc_t:
            await yt.fetch_metadata("dQw4w9WgXcQ", "https://www.youtube.com/watch?v=dQw4w9WgXcQ")
    assert exc_t.value.code == ErrorCode.PROVIDER_TIMEOUT


@pytest.mark.asyncio
async def test_gemini_schema_repair_and_map_reduce_synthesis() -> None:
    calls = {"count": 0}

    def handler(_request: httpx.Request) -> httpx.Response:
        calls["count"] += 1
        if calls["count"] == 1:
            # First response fails schema validation (extra unexpected key)
            bad = {"title": "Bad", "summary": "S", "extra_field": 123}
            return httpx.Response(
                200,
                json={"candidates": [{"content": {"parts": [{"text": json.dumps(bad)}]}}]},
            )
        good = {
            "title": "TCP Basics",
            "summary": "Reliable Layer 4 transport.",
            "claims": [
                {
                    "text": "TCP guarantees ordered delivery.",
                    "citations": [{"chunk_id": "c1", "chunk_index": 0, "start_sec": 0.0}],
                }
            ],
            "revision_points": [],
            "flowchart_mermaid": "flowchart TD\n  A[SYN] --> B[ACK]",
            "flashcards": [],
            "questions": [],
        }
        return httpx.Response(
            200,
            json={"candidates": [{"content": {"parts": [{"text": json.dumps(good)}]}}]},
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        provider = GeminiProvider(
            api_key="gem-key",
            http_client=client,
            max_context_tokens=25,  # Force map-reduce across 2 chunks (20+20 > 25)
            map_chunk_tokens=20,
        )
        chunks = [_sample_chunk("c1", "s1", 0), _sample_chunk("c2", "s1", 1)]
        result = await provider.generate_study_output(
            source_title="OSI Lecture",
            chunks=chunks,
            language="hinglish",
            note_style="feynman",
            output_profile="standard",
        )

    assert calls["count"] == 3  # 1 failed + 1 repaired for batch 1, + 1 for batch 2
    assert len(result.claims) == 2
    assert result.title == "TCP Basics"


@pytest.mark.asyncio
async def test_gemini_schema_validation_failure_after_retry() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={"candidates": [{"content": {"parts": [{"text": "NOT JSON"}]}}]},
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        provider = GeminiProvider(api_key="gem-key", http_client=client)
        with pytest.raises(SamjhoDomainError) as exc:
            await provider.generate_study_output(
                source_title="Bad",
                chunks=[_sample_chunk()],
                language="english",
                note_style="cornell",
                output_profile="standard",
            )
    assert exc.value.code == ErrorCode.SCHEMA_VALIDATION_FAILED


def test_verifier_strips_uncited_cross_source_and_out_of_bounds_claims() -> None:
    chunk = _sample_chunk(chunk_id="real-c1", source_id="source-A", idx=0)
    raw = StudyOutputSchema(
        title="OSI Notes",
        summary="Summary text.",
        claims=[
            GroundedClaim(
                text="Valid grounded claim.",
                citations=[CitationRef(chunk_id="real-c1", chunk_index=0, start_sec=5.0)],
            ),
            GroundedClaim(
                text="Hallucinated claim with no citations.",
                citations=[],
            ),
            GroundedClaim(
                text="Claim citing out-of-bounds timestamp.",
                citations=[CitationRef(chunk_id="real-c1", chunk_index=0, start_sec=999.0)],
            ),
            GroundedClaim(
                text="Claim citing another source chunk.",
                citations=[CitationRef(chunk_id="other-source-chunk", chunk_index=0)],
            ),
        ],
        revision_points=[],
        flashcards=[
            FlashcardOutput(
                question="What is TCP?",
                answer="Reliable Layer 4 protocol.",
                citations=[CitationRef(chunk_id="real-c1", chunk_index=0, start_sec=1.0)],
            )
        ],
        questions=[
            QuestionOutput(
                marks=2,
                prompt="Define TCP without citation.",
                answer="Uncited answer.",
                citations=[],
            )
        ],
    )

    verified = verify_study_output(source_id="source-A", raw_output=raw, source_chunks=[chunk])
    assert len(verified.claims) == 1
    assert verified.claims[0].text == "Valid grounded claim."
    assert len(verified.flashcards) == 1
    assert len(verified.questions) == 0
    assert verified.verification_passed_count == 2
    assert verified.verification_flagged_count == 4
    assert len(verified.unverified_claims) == 4
