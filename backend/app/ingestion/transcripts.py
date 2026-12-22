from __future__ import annotations

import re
from dataclasses import dataclass

_SRT_TIME_RE = re.compile(
    r"(?P<h>\d{1,2}):(?P<m>\d{2}):(?P<s>\d{2})[.,](?P<ms>\d{3})"
)
_CUE_LINE_RE = re.compile(
    r"(\d{1,2}:\d{2}:\d{2}[.,]\d{3})\s*-->\s*(\d{1,2}:\d{2}:\d{2}[.,]\d{3})"
)
_TAG_RE = re.compile(r"<[^>]+>")


@dataclass(frozen=True)
class TranscriptSegment:
    text: str
    start_sec: float | None = None
    end_sec: float | None = None
    page_num: int | None = None


def _to_seconds(ts: str) -> float:
    match = _SRT_TIME_RE.search(ts)
    if not match:
        return 0.0
    hours = int(match.group("h"))
    minutes = int(match.group("m"))
    seconds = int(match.group("s"))
    millis = int(match.group("ms"))
    return hours * 3600 + minutes * 60 + seconds + millis / 1000.0


def parse_transcript(raw_text: str, fmt: str = "txt") -> list[TranscriptSegment]:
    """Parse plain text, SRT, or WebVTT transcripts into timestamped segments."""
    text = raw_text.lstrip("\ufeff").replace("\r\n", "\n").strip()
    if not text:
        return []

    normalized_fmt = fmt.lower().lstrip(".")
    if normalized_fmt in {"srt", "vtt"}:
        segments: list[TranscriptSegment] = []
        blocks = re.split(r"\n{2,}", text)
        for block in blocks:
            lines = [line.strip() for line in block.split("\n") if line.strip()]
            if not lines or lines[0].upper().startswith("WEBVTT"):
                continue
            time_idx = -1
            start_sec = 0.0
            end_sec = 0.0
            for idx, line in enumerate(lines):
                cue_match = _CUE_LINE_RE.search(line)
                if cue_match:
                    time_idx = idx
                    start_sec = _to_seconds(cue_match.group(1))
                    end_sec = _to_seconds(cue_match.group(2))
                    break
            if time_idx == -1:
                continue
            body_lines = lines[time_idx + 1 :]
            cleaned = _TAG_RE.sub("", " ".join(body_lines)).strip()
            if cleaned:
                segments.append(
                    TranscriptSegment(text=cleaned, start_sec=start_sec, end_sec=end_sec)
                )
        if segments:
            return segments

    # Plain text fallback (split by paragraph)
    paragraphs = [p.strip() for p in re.split(r"\n{2,}", text) if p.strip()]
    if not paragraphs:
        paragraphs = [text]
    return [TranscriptSegment(text=p) for p in paragraphs]
