from __future__ import annotations

import io
from pathlib import Path

from docx import Document as DocxDocument
from pptx import Presentation
from pypdf import PdfReader

from app.domain.errors import ErrorCode, SamjhoDomainError
from app.ingestion.transcripts import TranscriptSegment, parse_transcript


def extract_document_segments(
    filename: str,
    data: bytes,
    *,
    max_pdf_pages: int = 300,
) -> tuple[list[TranscriptSegment], int]:
    """
    Extract page- or slide-attributed segments from PDF, DOCX, PPTX, TXT, SRT, or VTT.
    Returns (segments, page_or_slide_count).
    """
    ext = Path(filename).suffix.lower()

    if ext == ".pdf":
        reader = PdfReader(io.BytesIO(data))
        page_count = len(reader.pages)
        if page_count > max_pdf_pages:
            raise SamjhoDomainError(
                ErrorCode.FILE_TOO_LARGE,
                f"PDF has {page_count} pages, exceeding the {max_pdf_pages}-page limit.",
                hint="Split the PDF into smaller chapters and upload again.",
                retryable=True,
                http_status=413,
            )
        segments: list[TranscriptSegment] = []
        for idx, page in enumerate(reader.pages, start=1):
            text = (page.extract_text() or "").strip()
            if text:
                segments.append(TranscriptSegment(text=text, page_num=idx))
        if not segments:
            raise SamjhoDomainError(
                ErrorCode.TRANSCRIPT_UNAVAILABLE,
                "This PDF contains no selectable text (it may be scanned images).",
                hint="Upload a text-based PDF or paste the extracted text.",
                retryable=True,
                http_status=400,
            )
        return segments, page_count

    if ext == ".docx":
        doc = DocxDocument(io.BytesIO(data))
        segments = []
        section_idx = 1
        for para in doc.paragraphs:
            text = para.text.strip()
            if text:
                segments.append(TranscriptSegment(text=text, page_num=section_idx))
                if len(segments) % 10 == 0:
                    section_idx += 1
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    segments.append(TranscriptSegment(text=row_text, page_num=section_idx))
        if not segments:
            raise SamjhoDomainError(
                ErrorCode.TRANSCRIPT_UNAVAILABLE,
                "This DOCX file contained no readable text.",
                retryable=True,
                http_status=400,
            )
        return segments, section_idx

    if ext == ".pptx":
        prs = Presentation(io.BytesIO(data))
        segments = []
        for slide_idx, slide in enumerate(prs.slides, start=1):
            parts: list[str] = []
            for shape in slide.shapes:
                if getattr(shape, "has_text_frame", False):
                    txt = shape.text_frame.text.strip()
                    if txt:
                        parts.append(txt)
            if parts:
                segments.append(TranscriptSegment(text="\n".join(parts), page_num=slide_idx))
        if not segments:
            raise SamjhoDomainError(
                ErrorCode.TRANSCRIPT_UNAVAILABLE,
                "This PPTX file contained no readable slide text.",
                retryable=True,
                http_status=400,
            )
        return segments, len(prs.slides)

    if ext in {".txt", ".srt", ".vtt"}:
        decoded = data.decode("utf-8")
        segments = parse_transcript(decoded, fmt=ext.lstrip("."))
        if not segments:
            raise SamjhoDomainError(
                ErrorCode.TRANSCRIPT_UNAVAILABLE,
                "This transcript file was empty or unparseable.",
                retryable=True,
                http_status=400,
            )
        return segments, 1

    raise SamjhoDomainError(
        ErrorCode.INVALID_FILE_TYPE,
        f"Unsupported upload extension '{ext}'.",
        retryable=False,
        http_status=400,
    )


def score_source_quality(segments: list[TranscriptSegment], *, source_type: str) -> int:
    """Transparent 0–100 quality heuristic based on structure and substance."""
    if not segments:
        return 0
    total_chars = sum(len(s.text) for s in segments)
    score = 45
    if source_type in {"wikipedia", "arxiv"}:
        score += 20
    elif source_type in {"pdf", "docx", "pptx"}:
        score += 15
    elif source_type == "youtube":
        score += 10
    if total_chars > 500:
        score += 15
    if total_chars > 2000:
        score += 10
    if len(segments) >= 3:
        score += 10
    return min(100, score)
