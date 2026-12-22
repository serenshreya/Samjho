from __future__ import annotations

from abc import ABC, abstractmethod

from app.domain.schemas import StudyOutputSchema
from app.ingestion.chunker import ChunkPayload


class LLMProvider(ABC):
    """Provider-agnostic adapter so Gemini or other models can be swapped cleanly."""

    @property
    @abstractmethod
    def name(self) -> str: ...

    @property
    @abstractmethod
    def supports_youtube_url(self) -> bool: ...

    @abstractmethod
    async def extract_video_transcript(self, *, canonical_url: str, language: str) -> str | None:
        """Optionally extract transcript via provider-supported public YouTube URL input."""

    @abstractmethod
    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Generate embedding vectors for chunked source text."""

    @abstractmethod
    async def generate_study_output(
        self,
        *,
        source_title: str,
        chunks: list[ChunkPayload],
        language: str,
        note_style: str,
        output_profile: str,
    ) -> StudyOutputSchema:
        """Generate schema-validated, chunk-cited study notes (with map-reduce for long sources)."""

    async def simplify_paragraph(self, *, text: str, language: str) -> str:
        """Re-explain a paragraph more simply ('Samajh nahi aaya')."""
        return f"Simple version ({language}): {text}"
