from __future__ import annotations

import io
import json
import zipfile

import httpx
import pytest
from docx import Document as DocxDocument
from fastapi.testclient import TestClient
from pptx import Presentation
from reportlab.pdfgen import canvas

from app.ai.gemini_provider import GeminiProvider
from app.ai.provider import LLMProvider
from app.config import Settings
from app.db.session import Database
from app.domain.schemas import (
    CitationRef,
    FlashcardOutput,
    GroundedClaim,
    JobStatus,
    StudyOutputSchema,
)
from app.ingestion.chunker import ChunkPayload
from app.ingestion.wikipedia import WikipediaClient
from app.main import create_app
from app.storage.adapter import LocalPrivateStorage


class Phase2FakeProvider(LLMProvider):
    @property
    def name(self) -> str:
        return "fake-phase2"

    @property
    def supports_youtube_url(self) -> bool:
        return False

    async def extract_video_transcript(self, *, canonical_url: str, language: str) -> str | None:
        return None

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [[0.5, 0.2, 0.8] for _ in texts]

    async def generate_study_output(
        self,
        *,
        source_title: str,
        chunks: list[ChunkPayload],
        language: str,
        note_style: str,
        output_profile: str,
    ) -> StudyOutputSchema:
        first = chunks[0]
        return StudyOutputSchema(
            title=f"Notes on {source_title}",
            summary=f"Simple {language} summary using {note_style}.",
            claims=[
                GroundedClaim(
                    text="Main concept cited from the source.",
                    citations=[
                        CitationRef(
                            chunk_id=first.id,
                            chunk_index=first.chunk_index,
                            page_num=first.page_num,
                            quote=first.text[:80],
                        )
                    ],
                )
            ],
            revision_points=[
                GroundedClaim(
                    text="Key exam takeaway.",
                    citations=[
                        CitationRef(
                            chunk_id=first.id,
                            chunk_index=first.chunk_index,
                            page_num=first.page_num,
                        )
                    ],
                )
            ],
            flowchart_mermaid="flowchart TD\n  A[Source] --> B[Summary]",
            flashcards=[
                FlashcardOutput(
                    question="What is the core idea?",
                    answer="Cited directly from the uploaded material.",
                    citations=[
                        CitationRef(
                            chunk_id=first.id,
                            chunk_index=first.chunk_index,
                            page_num=first.page_num,
                        )
                    ],
                )
            ],
            questions=[],
        )

    async def simplify_paragraph(self, *, text: str, language: str) -> str:
        return f"Asaan bhasha ({language}): {text[:40]}"


def _make_sample_pdf(text: str) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    c.drawString(72, 720, text)
    c.showPage()
    c.save()
    return buf.getvalue()


def _make_sample_docx(text: str) -> bytes:
    buf = io.BytesIO()
    doc = DocxDocument()
    doc.add_paragraph(text)
    doc.save(buf)
    return buf.getvalue()


def _make_sample_pptx(text: str) -> bytes:
    buf = io.BytesIO()
    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = "Lecture Slide"
    slide.placeholders[1].text = text
    prs.save(buf)
    return buf.getvalue()


def _build_app(tmp_path):
    settings = Settings(
        database_url=f"sqlite:///{(tmp_path / 'phase2.db').as_posix()}",
        local_storage_path=str(tmp_path / "storage"),
        max_pdf_pages=5,
    )
    db = Database(settings.database_url)
    storage = LocalPrivateStorage(settings.local_storage_path)

    def wiki_handler(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "query": {
                    "pages": {
                        "123": {
                            "title": "OSI model",
                            "extract": "The OSI model has seven conceptual layers.\n\nLayer 7 covers application security.",
                        }
                    }
                }
            },
        )

    wiki = WikipediaClient(
        user_agent="SamjhoTest/1.0",
        http_client=httpx.AsyncClient(transport=httpx.MockTransport(wiki_handler)),
        resolve_dns=False,
    )
    return create_app(
        settings=settings,
        database=db,
        storage=storage,
        provider=Phase2FakeProvider(),
        wikipedia_client=wiki,
        resolve_dns=False,
    )


def test_pdf_upload_guest_isolation_simplify_export_and_delete(tmp_path) -> None:
    app = _build_app(tmp_path)
    guest_a = TestClient(app)
    guest_b = TestClient(app)

    pdf_bytes = _make_sample_pdf("Thermodynamics first law conserves total energy.")
    upload = guest_a.post(
        "/api/v1/sources/upload",
        files={"file": ("thermo.pdf", pdf_bytes, "application/pdf")},
        data={"language": "hinglish", "note_style": "feynman"},
    )
    assert upload.status_code == 202
    job_id = upload.json()["id"]
    source_id = upload.json()["source_id"]

    # Guest A can read workspace
    ws = guest_a.get(f"/api/v1/study-sets/{job_id}")
    assert ws.status_code == 200
    assert ws.json()["job"]["status"] == JobStatus.COMPLETED.value
    assert ws.json()["chunks"][0]["page_num"] == 1

    # Guest B is blocked from Guest A's private study set & deletion
    assert guest_b.get(f"/api/v1/study-sets/{job_id}").status_code == 403
    assert guest_b.delete(f"/api/v1/sources/{source_id}").status_code == 403

    # Simplify ("Samajh nahi aaya")
    simp = guest_a.post(
        f"/api/v1/study-sets/{job_id}/simplify",
        json={"text": "Internal energy changes equal heat added minus work done.", "language": "hinglish"},
    )
    assert simp.status_code == 200
    assert "Asaan bhasha" in simp.json()["simplified"]

    # Real PDF export
    pdf_exp = guest_a.post(f"/api/v1/study-sets/{job_id}/export", json={"format": "pdf"})
    assert pdf_exp.status_code == 200
    assert pdf_exp.content.startswith(b"%PDF-")

    # Real DOCX export
    docx_exp = guest_a.post(f"/api/v1/study-sets/{job_id}/export", json={"format": "docx"})
    assert docx_exp.status_code == 200
    with zipfile.ZipFile(io.BytesIO(docx_exp.content)) as zf:
        assert "word/document.xml" in zf.namelist()

    # Hard delete removes DB row + stored file
    deleted = guest_a.delete(f"/api/v1/sources/{source_id}")
    assert deleted.status_code == 200
    assert deleted.json()["deleted"] is True


def test_docx_pptx_and_wikipedia_ingestion(tmp_path) -> None:
    app = _build_app(tmp_path)
    client = TestClient(app)

    docx_resp = client.post(
        "/api/v1/sources/upload",
        files={
            "file": (
                "notes.docx",
                _make_sample_docx("Binary search runs in logarithmic time."),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert docx_resp.status_code == 202
    assert client.get(f"/api/v1/jobs/{docx_resp.json()['id']}").json()["status"] == "COMPLETED"

    pptx_resp = client.post(
        "/api/v1/sources/upload",
        files={
            "file": (
                "slides.pptx",
                _make_sample_pptx("HTTP status 429 indicates rate limiting."),
                "application/vnd.openxmlformats-officedocument.presentationml.presentation",
            )
        },
    )
    assert pptx_resp.status_code == 202
    assert client.get(f"/api/v1/jobs/{pptx_resp.json()['id']}").json()["status"] == "COMPLETED"

    wiki_resp = client.post(
        "/api/v1/jobs",
        json={"source_url": "https://en.wikipedia.org/wiki/OSI_model", "language": "hinglish"},
    )
    assert wiki_resp.status_code == 202
    ws = client.get(f"/api/v1/study-sets/{wiki_resp.json()['id']}").json()
    assert ws["job"]["status"] == "COMPLETED"
    assert ws["source"]["license"] == "CC BY-SA 4.0"
    assert "Wikipedia" in ws["source"]["attribution"]


@pytest.mark.asyncio
async def test_gemini_embedding_2_sends_768_dimensions() -> None:
    captured: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["body"] = json.loads(request.content.decode("utf-8"))
        return httpx.Response(200, json={"embedding": {"values": [0.1, 0.2, 0.3]}})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        provider = GeminiProvider(
            api_key="test-key",
            embed_model="gemini-embedding-2",
            embed_dim=768,
            http_client=client,
        )
        vecs = await provider.embed_texts(["hello world"])

    assert vecs == [[0.1, 0.2, 0.3]]
    assert "gemini-embedding-2:embedContent" in str(captured["url"])
    assert captured["body"]["outputDimensionality"] == 768  # type: ignore[index]
