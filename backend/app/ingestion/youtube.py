from __future__ import annotations

import re
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime

import httpx

from app.ai.provider import LLMProvider
from app.domain.errors import ErrorCode, SamjhoDomainError
from app.ingestion.transcripts import TranscriptSegment, parse_transcript

_ISO_DURATION_RE = re.compile(
    r"^P(?:(?P<days>\d+)D)?(?:T(?:(?P<hours>\d+)H)?(?:(?P<minutes>\d+)M)?(?:(?P<seconds>\d+)S)?)?$"
)

CaptionFetcher = Callable[[str, str], Awaitable[tuple[str, str] | None]]


def parse_iso8601_duration(raw: str | None) -> int | None:
    if not raw:
        return None
    match = _ISO_DURATION_RE.match(raw)
    if not match:
        return None
    days = int(match.group("days") or 0)
    hours = int(match.group("hours") or 0)
    minutes = int(match.group("minutes") or 0)
    seconds = int(match.group("seconds") or 0)
    return days * 86400 + hours * 3600 + minutes * 60 + seconds


@dataclass(frozen=True)
class YouTubeMetadata:
    video_id: str
    canonical_url: str
    title: str
    channel_title: str
    duration_seconds: int | None
    license: str
    privacy_status: str
    caption_track_ids: list[str] = field(default_factory=list)
    fetched_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def to_dict(self) -> dict[str, object]:
        return {
            "video_id": self.video_id,
            "canonical_url": self.canonical_url,
            "title": self.title,
            "channel_title": self.channel_title,
            "duration_seconds": self.duration_seconds,
            "license": self.license,
            "privacy_status": self.privacy_status,
            "caption_track_ids": self.caption_track_ids,
            "fetched_at": self.fetched_at.isoformat(),
        }


@dataclass(frozen=True)
class YouTubeExtractionResult:
    metadata: YouTubeMetadata
    segments: list[TranscriptSegment]
    extraction_method: str  # "official_captions" | "provider_multimodal_url"


class YouTubeIngestionClient:
    """Official YouTube Data API v3 client with strict non-scraping extraction cascade."""

    BASE_URL = "https://www.googleapis.com/youtube/v3"

    def __init__(
        self,
        *,
        api_key: str,
        oauth_access_token: str = "",
        timeout_seconds: float = 12.0,
        http_client: httpx.AsyncClient | None = None,
        caption_fetcher: CaptionFetcher | None = None,
        enable_provider_url_mode: bool = False,
    ) -> None:
        self.api_key = api_key
        self.oauth_access_token = oauth_access_token
        self.timeout_seconds = timeout_seconds
        self._http_client = http_client
        self._caption_fetcher = caption_fetcher
        self.enable_provider_url_mode = enable_provider_url_mode

    def _raise_api_error(self, response: httpx.Response, context: str) -> None:
        status = response.status_code
        body_lower = response.text.lower()
        if status == 429 or (
            status == 403
            and ("quotaexceeded" in body_lower or "dailylimitexceeded" in body_lower)
        ):
            raise SamjhoDomainError(
                ErrorCode.QUOTA_EXCEEDED,
                f"YouTube API quota exceeded while fetching {context}.",
                hint="Retry later or paste the video transcript directly.",
                retryable=True,
                http_status=429,
            )
        if status >= 500:
            raise SamjhoDomainError(
                ErrorCode.PROVIDER_TIMEOUT,
                f"YouTube API temporarily unavailable ({status}).",
                hint="Retry in a few moments.",
                retryable=True,
                http_status=503,
            )
        raise SamjhoDomainError(
            ErrorCode.INVALID_URL,
            f"YouTube API rejected request for {context} (HTTP {status}).",
            hint="Confirm the video link is public and valid, or paste a transcript.",
            retryable=False,
            http_status=400,
        )

    async def fetch_metadata(self, video_id: str, canonical_url: str) -> YouTubeMetadata:
        if not self.api_key:
            # No official API key configured — return minimal metadata so cascade can continue safely.
            return YouTubeMetadata(
                video_id=video_id,
                canonical_url=canonical_url,
                title=f"YouTube Video ({video_id})",
                channel_title="Unknown Channel",
                duration_seconds=None,
                license="youtube-standard",
                privacy_status="unknown",
            )

        timeout = httpx.Timeout(self.timeout_seconds)
        owns_client = self._http_client is None
        client = self._http_client or httpx.AsyncClient(timeout=timeout)
        try:
            try:
                vid_resp = await client.get(
                    f"{self.BASE_URL}/videos",
                    params={
                        "part": "snippet,contentDetails,status",
                        "id": video_id,
                        "key": self.api_key,
                    },
                    timeout=timeout,
                )
            except httpx.TimeoutException as exc:
                raise SamjhoDomainError(
                    ErrorCode.PROVIDER_TIMEOUT,
                    "Timed out waiting for YouTube Data API v3.",
                    hint="Check network stability and retry, or paste the transcript.",
                    retryable=True,
                    http_status=504,
                ) from exc

            if vid_resp.status_code != 200:
                self._raise_api_error(vid_resp, "video metadata")

            payload = vid_resp.json()
            items = payload.get("items") or []
            if not items:
                raise SamjhoDomainError(
                    ErrorCode.TRANSCRIPT_UNAVAILABLE,
                    "This YouTube video was not found or is private.",
                    hint="Ensure the video is public, or paste/upload its transcript.",
                    retryable=True,
                    http_status=404,
                )

            item = items[0]
            snippet = item.get("snippet") or {}
            content_details = item.get("contentDetails") or {}
            status_obj = item.get("status") or {}
            privacy = str(status_obj.get("privacyStatus") or "public")
            license_val = str(status_obj.get("license") or "youtube")

            if privacy != "public":
                raise SamjhoDomainError(
                    ErrorCode.TRANSCRIPT_UNAVAILABLE,
                    f"Video privacy is '{privacy}'; automated extraction requires a public video.",
                    hint="Paste or upload a transcript for private or unlisted lectures.",
                    retryable=True,
                    http_status=200,
                )

            # Optional authorized captions.list check (401/403 degrades gracefully when unauthorized)
            caption_track_ids: list[str] = []
            headers: dict[str, str] = {}
            if self.oauth_access_token:
                headers["Authorization"] = f"Bearer {self.oauth_access_token}"
            try:
                cap_resp = await client.get(
                    f"{self.BASE_URL}/captions",
                    params={
                        "part": "snippet",
                        "videoId": video_id,
                        "key": self.api_key,
                    },
                    headers=headers,
                    timeout=timeout,
                )
                if cap_resp.status_code == 200:
                    cap_items = cap_resp.json().get("items") or []
                    caption_track_ids = [
                        str(track["id"]) for track in cap_items if track.get("id")
                    ]
                elif cap_resp.status_code == 429:
                    self._raise_api_error(cap_resp, "caption list")
            except httpx.TimeoutException:
                # Non-fatal for captions.list; cascade handles fallback cleanly.
                caption_track_ids = []

            return YouTubeMetadata(
                video_id=video_id,
                canonical_url=canonical_url,
                title=str(snippet.get("title") or f"YouTube Video ({video_id})"),
                channel_title=str(snippet.get("channelTitle") or "Unknown Channel"),
                duration_seconds=parse_iso8601_duration(content_details.get("duration")),
                license=license_val,
                privacy_status=privacy,
                caption_track_ids=caption_track_ids,
            )
        finally:
            if owns_client:
                await client.aclose()

    async def extract(
        self,
        *,
        video_id: str,
        canonical_url: str,
        language: str,
        provider: LLMProvider,
    ) -> YouTubeExtractionResult:
        """
        Strict supported extraction cascade (zero yt-dlp, zero unofficial scrapers):
          1. Official captions/transcript track if available & permitted.
          2. Provider multimodal/URL ingestion ONLY when explicitly supported & configured.
          3. Raise typed TRANSCRIPT_UNAVAILABLE -> job enters NEEDS_USER_TRANSCRIPT.
        """
        metadata = await self.fetch_metadata(video_id, canonical_url)

        # Step 1: Official captions track (only when authorized & returned)
        if metadata.caption_track_ids and self._caption_fetcher is not None:
            for track_id in metadata.caption_track_ids:
                fetched = await self._caption_fetcher(video_id, track_id)
                if fetched:
                    raw_caption, fmt = fetched
                    segments = parse_transcript(raw_caption, fmt=fmt)
                    if segments:
                        return YouTubeExtractionResult(
                            metadata=metadata,
                            segments=segments,
                            extraction_method="official_captions",
                        )

        # Step 2: Explicit provider-capable multimodal URL mode (e.g., Gemini public YouTube URL)
        if (
            self.enable_provider_url_mode
            and provider.supports_youtube_url
            and metadata.privacy_status in {"public", "unknown"}
        ):
            raw_transcript = await provider.extract_video_transcript(
                canonical_url=canonical_url,
                language=language,
            )
            if raw_transcript and raw_transcript.strip():
                segments = parse_transcript(raw_transcript, fmt="txt")
                if segments:
                    return YouTubeExtractionResult(
                        metadata=metadata,
                        segments=segments,
                        extraction_method="provider_multimodal_url",
                    )

        # Step 3: Clean typed failure -> transitions job to NEEDS_USER_TRANSCRIPT (never hangs)
        raise SamjhoDomainError(
            ErrorCode.TRANSCRIPT_UNAVAILABLE,
            "No official captions or configured video-URL extractor could retrieve a transcript for this lecture.",
            hint="Paste the lecture transcript text or upload a .txt / .srt / .vtt file to continue without losing your link or language.",
            retryable=True,
            http_status=200,
        )
