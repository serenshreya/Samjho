# Samjho Architecture

## High-Level Flow
`Input → Validate → Extract text → Clean → Deduplicate & Score → Chunk (page/timestamp) → Embed → Store (Postgres + pgvector) → Generate → Verify against source → Show → Export`

## Components
1. **Frontend (`frontend/`):** Next.js (App Router) + TypeScript + Tailwind CSS v4 + Motion + React Flow (study map) + Mermaid (flowcharts).
2. **Backend (`backend/`):** Python FastAPI + Pydantic v2 + SQLAlchemy 2 + PostgreSQL job worker.
3. **Database:** PostgreSQL + `pgvector` (HNSW vector index for source-chunk RAG retrieval).
4. **Object Storage:** S3-compatible private bucket (Cloudflare R2 in prod, local disk or MinIO in dev). All uploads are private by default and hard-deletable.
5. **AI Provider:** Abstract `AIProvider` interface with `GeminiProvider` as the default implementation so models can be swapped cleanly.
6. **Public Source Cache:** Normalized canonical URL + language + note style + prompt version cache for Wikipedia, arXiv, OpenAlex, and public YouTube lectures.

## Six Screens
1. **Home (`/`)**: Floating pill nav, oversized ghost watermark, serif headline, 4 floating interactive cards (Research paper, Revision sheet, Flowchart, Flashcards), 3-step link/upload box, preset chips.
2. **Processing (`/processing/[jobId]`)**: Honest SSE progress steps with themed animation and clear error recovery.
3. **Study Workspace (`/study/[setId]`)**: Source panel (left), Notes/Flowchart/Questions/Flashcards/Quiz tabs (center), RAG chatbot drawer with citations (right).
4. **Library (`/library`)**: Saved notes, React Flow study map (red/yellow/green nodes), Aura points, streak, PYQ manager.
5. **Themes (`/themes`)**: Token-driven theme gallery with live preview and optional pack toggle.
6. **Cyber Lab (`/cyber-lab`)**: Defensive security lessons (OSI layers, phishing, web attacks & defence) and quizzes.

## Note Styles & Verified Origins
- **Feynman:** Inspired by physicist Richard Feynman's habit of explaining concepts plainly to expose gaps in understanding.
- **Cornell:** Created by Prof. Walter Pauk at Cornell University (1940s–50s): Cue, Notes, and Summary sections.
- **Active Recall:** Rooted in cognitive psychology's *testing effect* (Abbott 1909, Gates 1917, Roediger & Karpicke 2006).
- **Spaced Repetition:** Builds on Hermann Ebbinghaus's forgetting curve (1885), Sebastian Leitner's box system (1972), and the SM-2 algorithm (1987).
- **Kaizen-inspired:** Adapted from the Japanese concept *Kaizen* (continuous small improvement, popularized by Masaaki Imai in 1986) into small daily steps.
- **Indian Revision Traditions:** Informed by traditional oral recitation, rhythmic repetition (*swadhyaya* / *shruti*–*smriti*), structured Q&A commentary, and teaching aloud.
