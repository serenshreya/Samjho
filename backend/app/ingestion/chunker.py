from __future__ import annotations

import hashlib
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from app.ingestion.transcripts import TranscriptSegment


@dataclass(frozen=True)
class ChunkPayload:
    id: str
    source_id: str
    chunk_index: int
    text: str
    start_sec: float | None
    end_sec: float | None
    page_num: int | None
    license: str
    fetched_at: datetime
    token_count: int


def estimate_tokens(text: str) -> int:
    """Fast deterministic token approximation (~4 chars/token)."""
    return max(1, (len(text) + 3) // 4)


def compute_content_hash(segments: list[TranscriptSegment]) -> str:
    joined = "\n".join(seg.text.strip() for seg in segments if seg.text.strip())
    return hashlib.sha256(joined.encode("utf-8")).hexdigest()


def chunk_segments(
    source_id: str,
    segments: list[TranscriptSegment],
    *,
    license_name: str,
    fetched_at: datetime | None = None,
    max_tokens: int = 350,
    overlap_segments: int = 0,
) -> list[ChunkPayload]:
    """Deterministically group segments into citation-bearing chunks."""
    if not segments:
        return []

    timestamp = fetched_at or datetime.now(UTC)
    chunks: list[ChunkPayload] = []
    bucket: list[TranscriptSegment] = []
    bucket_tokens = 0

    def flush() -> None:
        if not bucket:
            return
        combined = " ".join(s.text.strip() for s in bucket if s.text.strip()).strip()
        if not combined:
            return
        starts = [s.start_sec for s in bucket if s.start_sec is not None]
        ends = [s.end_sec for s in bucket if s.end_sec is not None]
        pages = [s.page_num for s in bucket if s.page_num is not None]
        chunks.append(
            ChunkPayload(
                id=str(uuid.uuid4()),
                source_id=source_id,
                chunk_index=len(chunks),
                text=combined,
                start_sec=min(starts) if starts else None,
                end_sec=max(ends) if ends else None,
                page_num=min(pages) if pages else None,
                license=license_name,
                fetched_at=timestamp,
                token_count=estimate_tokens(combined),
            )
        )

    for seg in segments:
        seg_tokens = estimate_tokens(seg.text)
        # Split oversized individual segments safely by words
        if seg_tokens > max_tokens:
            if bucket:
                flush()
                bucket = []
                bucket_tokens = 0
            words = seg.text.split()
            word_step = max(20, max_tokens // 2 * 2)
            for start_i in range(0, len(words), word_step):
                part = " ".join(words[start_i : start_i + word_step]).strip()
                if part:
                    bucket = [
                        TranscriptSegment(
                            text=part,
                            start_sec=seg.start_sec,
                            end_sec=seg.end_sec,
                            page_num=seg.page_num,
                        )
                    ]
                    flush()
            bucket = []
            bucket_tokens = 0
            continue

        if bucket and bucket_tokens + seg_tokens > max_tokens:
            flush()
            if overlap_segments > 0:
                bucket = bucket[-overlap_segments:]
                bucket_tokens = sum(estimate_tokens(s.text) for s in bucket)
            else:
                bucket = []
                bucket_tokens = 0

        bucket.append(seg)
        bucket_tokens += seg_tokens

    flush()
    return chunks
