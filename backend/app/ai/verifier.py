from __future__ import annotations

from app.domain.schemas import (
    CitationRef,
    FlashcardOutput,
    GroundedClaim,
    QuestionOutput,
    StudyOutputSchema,
    VerifiedStudyOutput,
)
from app.ingestion.chunker import ChunkPayload


def _filter_valid_citations(
    citations: list[CitationRef],
    chunk_map: dict[str, ChunkPayload],
) -> list[CitationRef]:
    """Keep only citations that exist in the active source_id's chunks with valid bounds."""
    valid: list[CitationRef] = []
    for ref in citations:
        chunk = chunk_map.get(ref.chunk_id)
        if chunk is None:
            continue
        if ref.chunk_index != chunk.chunk_index:
            continue
        if chunk.start_sec is not None and ref.start_sec is not None and (
            ref.start_sec < chunk.start_sec - 1.0
            or (chunk.end_sec is not None and ref.start_sec > chunk.end_sec + 1.0)
        ):
            continue
        if (
            chunk.page_num is not None
            and ref.page_num is not None
            and ref.page_num != chunk.page_num
        ):
            continue
        valid.append(
            CitationRef(
                chunk_id=chunk.id,
                chunk_index=chunk.chunk_index,
                start_sec=chunk.start_sec if ref.start_sec is None else ref.start_sec,
                end_sec=chunk.end_sec if ref.end_sec is None else ref.end_sec,
                page_num=chunk.page_num if ref.page_num is None else ref.page_num,
                quote=ref.quote.strip()[:280],
            )
        )
    return valid


def verify_study_output(
    *,
    source_id: str,
    raw_output: StudyOutputSchema,
    source_chunks: list[ChunkPayload],
) -> VerifiedStudyOutput:
    """
    Deterministic source-verification pass:
    - Verifies every citation references an actual chunk from the active source_id.
    - Strips claims lacking valid chunk/timestamp/page citations and records them in unverified_claims.
    """
    chunk_map = {chunk.id: chunk for chunk in source_chunks if chunk.source_id == source_id}
    unverified: list[str] = []
    passed = 0
    flagged = 0

    verified_claims: list[GroundedClaim] = []
    for claim in raw_output.claims:
        valid_cites = _filter_valid_citations(claim.citations, chunk_map)
        if valid_cites:
            verified_claims.append(GroundedClaim(text=claim.text, citations=valid_cites))
            passed += 1
        else:
            unverified.append(claim.text)
            flagged += 1

    verified_revision: list[GroundedClaim] = []
    for point in raw_output.revision_points:
        valid_cites = _filter_valid_citations(point.citations, chunk_map)
        if valid_cites:
            verified_revision.append(GroundedClaim(text=point.text, citations=valid_cites))
            passed += 1
        else:
            unverified.append(point.text)
            flagged += 1

    verified_cards: list[FlashcardOutput] = []
    for card in raw_output.flashcards:
        valid_cites = _filter_valid_citations(card.citations, chunk_map)
        if valid_cites:
            verified_cards.append(
                FlashcardOutput(question=card.question, answer=card.answer, citations=valid_cites)
            )
            passed += 1
        else:
            unverified.append(f"Flashcard: {card.question}")
            flagged += 1

    verified_questions: list[QuestionOutput] = []
    for q in raw_output.questions:
        valid_cites = _filter_valid_citations(q.citations, chunk_map)
        if valid_cites:
            verified_questions.append(
                QuestionOutput(
                    marks=q.marks,
                    prompt=q.prompt,
                    answer=q.answer,
                    citations=valid_cites,
                )
            )
            passed += 1
        else:
            unverified.append(f"Question ({q.marks}m): {q.prompt}")
            flagged += 1

    return VerifiedStudyOutput(
        source_id=source_id,
        title=raw_output.title,
        summary=raw_output.summary,
        claims=verified_claims,
        revision_points=verified_revision,
        flowchart_mermaid=raw_output.flowchart_mermaid,
        flashcards=verified_cards,
        questions=verified_questions,
        unverified_claims=unverified,
        verification_passed_count=passed,
        verification_flagged_count=flagged,
    )
