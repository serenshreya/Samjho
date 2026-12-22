from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class JobStatus(StrEnum):
    QUEUED = "QUEUED"
    VALIDATING = "VALIDATING"
    EXTRACTING = "EXTRACTING"
    CHUNKING = "CHUNKING"
    EMBEDDING = "EMBEDDING"
    GENERATING = "GENERATING"
    VERIFYING = "VERIFYING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    NEEDS_USER_TRANSCRIPT = "NEEDS_USER_TRANSCRIPT"


TERMINAL_STATUSES: frozenset[JobStatus] = frozenset(
    {JobStatus.COMPLETED, JobStatus.FAILED, JobStatus.NEEDS_USER_TRANSCRIPT}
)

ALLOWED_TRANSITIONS: dict[JobStatus, frozenset[JobStatus]] = {
    JobStatus.QUEUED: frozenset({JobStatus.VALIDATING, JobStatus.COMPLETED, JobStatus.FAILED}),
    JobStatus.VALIDATING: frozenset(
        {JobStatus.EXTRACTING, JobStatus.COMPLETED, JobStatus.FAILED, JobStatus.NEEDS_USER_TRANSCRIPT}
    ),
    JobStatus.EXTRACTING: frozenset(
        {JobStatus.CHUNKING, JobStatus.NEEDS_USER_TRANSCRIPT, JobStatus.FAILED, JobStatus.QUEUED}
    ),
    JobStatus.CHUNKING: frozenset({JobStatus.EMBEDDING, JobStatus.FAILED, JobStatus.QUEUED}),
    JobStatus.EMBEDDING: frozenset({JobStatus.GENERATING, JobStatus.FAILED, JobStatus.QUEUED}),
    JobStatus.GENERATING: frozenset({JobStatus.VERIFYING, JobStatus.FAILED, JobStatus.QUEUED}),
    JobStatus.VERIFYING: frozenset({JobStatus.COMPLETED, JobStatus.FAILED}),
    JobStatus.NEEDS_USER_TRANSCRIPT: frozenset({JobStatus.EXTRACTING, JobStatus.FAILED}),
    JobStatus.FAILED: frozenset({JobStatus.QUEUED}),
    JobStatus.COMPLETED: frozenset(),
}


class CitationRef(BaseModel):
    model_config = ConfigDict(extra="forbid")

    chunk_id: str = Field(..., min_length=1)
    chunk_index: int = Field(..., ge=0)
    start_sec: float | None = Field(default=None, ge=0)
    end_sec: float | None = Field(default=None, ge=0)
    page_num: int | None = Field(default=None, ge=1)
    quote: str = Field(default="", max_length=400)


class GroundedClaim(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(..., min_length=1)
    citations: list[CitationRef] = Field(default_factory=list)


class FlashcardOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: str = Field(..., min_length=1)
    answer: str = Field(..., min_length=1)
    citations: list[CitationRef] = Field(default_factory=list)


class QuestionOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    marks: int = Field(..., description="2, 5, or 10 marks")
    prompt: str = Field(..., min_length=1)
    answer: str = Field(..., min_length=1)
    citations: list[CitationRef] = Field(default_factory=list)


class StudyOutputSchema(BaseModel):
    """Strict Pydantic schema enforced on all LLM provider outputs."""

    model_config = ConfigDict(extra="forbid")

    title: str = Field(..., min_length=1, max_length=160)
    summary: str = Field(..., min_length=1)
    claims: list[GroundedClaim] = Field(default_factory=list)
    revision_points: list[GroundedClaim] = Field(default_factory=list)
    flowchart_mermaid: str = Field(default="flowchart TD\n  A[Start] --> B[Summary]")
    flashcards: list[FlashcardOutput] = Field(default_factory=list)
    questions: list[QuestionOutput] = Field(default_factory=list)


class VerifiedStudyOutput(BaseModel):
    """Final output after deterministic source-verification pass."""

    model_config = ConfigDict(extra="forbid")

    source_id: str
    title: str
    summary: str
    claims: list[GroundedClaim]
    revision_points: list[GroundedClaim]
    flowchart_mermaid: str
    flashcards: list[FlashcardOutput]
    questions: list[QuestionOutput]
    unverified_claims: list[str] = Field(default_factory=list)
    verification_passed_count: int = 0
    verification_flagged_count: int = 0


class JobCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_url: str = Field(..., min_length=1, max_length=2048)
    output_profile: str = Field(default="standard", min_length=1, max_length=64)
    language: str = Field(default="hinglish", min_length=2, max_length=32)
    note_style: str = Field(default="feynman", min_length=2, max_length=32)
    house_token: str | None = Field(default=None, max_length=64)


class TranscriptFallbackRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    transcript_text: str = Field(..., min_length=20, max_length=500_000)
    format: str = Field(default="txt", pattern="^(txt|srt|vtt)$")


class JobEventDTO(BaseModel):
    seq: int
    status: JobStatus
    progress_pct: int
    message: str
    error_code: str | None = None
    created_at: datetime


class JobResponse(BaseModel):
    id: str
    idempotency_key: str
    status: JobStatus
    progress_pct: int
    stage_message: str
    source_id: str | None = None
    canonical_url: str
    source_type: str
    output_profile: str
    language: str
    note_style: str
    prompt_version: str
    attempts: int
    max_attempts: int
    dead_lettered: bool = False
    cache_hit: bool = False
    error_code: str | None = None
    error_message: str | None = None
    error_hint: str | None = None
    retryable: bool = False
    source_metadata: dict[str, object] | None = None
    result: dict[str, object] | None = None
    last_event_seq: int = 0
    created_at: datetime
    updated_at: datetime
