<p align="center">
  <img src="docs/images/samjho-hero.jpg" alt="Samjho — Lecture in. Samajh out." width="100%" />
</p>

<h1 align="center">Samjho</h1>
<p align="center"><strong>Lecture in. Samajh out.</strong></p>
<p align="center">
  Open-source, free, ad-free study engine that turns lectures, links, and documents into clear, exam-ready notes — in <strong>Hinglish</strong> (default), English, Hindi, and more.
</p>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-d6a46c.svg?style=flat-square" /></a>
  <img alt="Price: Free Forever" src="https://img.shields.io/badge/Price-Free%20%26%20No%20Ads-5bbf88.svg?style=flat-square" />
  <img alt="Frontend: Next.js" src="https://img.shields.io/badge/Frontend-Next.js%2015%20%7C%20TypeScript-18100b.svg?style=flat-square" />
  <img alt="Backend: FastAPI" src="https://img.shields.io/badge/Backend-FastAPI%20%7C%20Python%203.11%2B-8f4a22.svg?style=flat-square" />
  <img alt="Database: PostgreSQL + pgvector" src="https://img.shields.io/badge/Data-PostgreSQL%20%2B%20pgvector-336791.svg?style=flat-square" />
</p>

<p align="center">
  <a href="#-architecture">Architecture</a> •
  <a href="#-data-smart-drainage-pipeline">Data Pipeline</a> •
  <a href="#-themes">Themes</a> •
  <a href="#-osi-security-model">Security (OSI)</a> •
  <a href="#-database-schema">Database Schema</a> •
  <a href="#-quick-start">Quick Start</a> •
  <a href="#-roadmap">Roadmap</a>
</p>

---

## Why Samjho?

Students waste hours juggling messy PDFs, long lecture recordings, and paywalled "study AI" apps. **Samjho** is built differently:

- **3 steps, no sign-up for your first try:** Paste a link or upload a file → Pick language → Press **Make notes**.
- **Grounded & honest:** Every claim is checked against the source with page or timestamp citations. Uncertain claims are flagged instead of hallucinated.
- **Open source & ad-free:** MIT licensed, free forever, no subscriptions, no dark patterns.
- **Accessible & calm:** Keyboard navigable, high-contrast tokens, respects `prefers-reduced-motion`, plus a one-click **Calm Mode** toggle.
- **Hinglish-first:** Explains concepts naturally in everyday Hinglish, English, Hindi, and regional scripts.

> **Current status:** **Phase 1 is live** (design token engine, 3 core themes + removable Archive/Four Houses pack, modular Home screen, FastAPI `/api/v1/health` & `/api/v1/themes`, CI, docs, and unit/component tests). Phases 2–5 add live PDF/Wikipedia/YouTube ingestion, `pgvector` RAG chat, React Flow study maps, Cyber Lab lessons, and PDF/DOCX exports.

---

## How It Transforms Lectures

<p align="center">
  <img src="docs/images/samjho-pipeline.jpg" alt="Samjho 3-step transformation pipeline: Sources to Intelligent Extraction to Exam-Ready Outputs" width="100%" />
</p>

| Inputs | Outputs | Learning Tools |
| --- | --- | --- |
| Public YouTube links (official API / Gemini URL) | Detailed notes | Source-cited AI chatbot (page/timestamp) |
| Pasted or uploaded transcripts (`.txt`, `.srt`, `.vtt`) | One-page revision sheet | **"Samajh nahi aaya"** simple re-explainer |
| Wikipedia articles (official REST API) | Mermaid flowcharts | **Study Map** (React Flow: red → yellow → green) |
| Research papers (arXiv, OpenAlex, Crossref, Unpaywall) | 3D flip flashcards (SM-2) | **Exam Night Mode** (ranks weak areas by hours left) |
| Publicly shared Google Docs | Quizzes & MCQs | **Teach-Back** (student explains, AI finds gaps) |
| PDF (including large), DOCX, PPTX | 2, 5 & 10-mark answers + Viva Qs | Aura points, streaks & PYQs (predicted Qs clearly labeled) |

**Exports:** PDF and DOCX.

---

## 🏗 Architecture

```mermaid
flowchart TD
    U["Student (Browser or Mobile)"] -->|"HTTPS (TLS 1.2+ / 1.3)"| FE["Next.js 15 Frontend (TypeScript + Tailwind v4 + Motion)"]
    FE -->|"REST + SSE Live Progress"| API["FastAPI Gateway (L7 Validation, Rate Limit, Guest Session)"]

    subgraph Core["Backend Processing & Intelligence"]
        API --> SEC["Security Guard (SSRF, Magic-Byte MIME, Zip-Bomb, Scan)"]
        SEC --> Q["PostgreSQL Job Queue"]
        Q --> W["Async Worker"]
        W --> DRAIN["Data Smart Drainage System"]
        DRAIN --> EXT["Official Extractors (Wikipedia, arXiv, OpenAlex, Crossref, Unpaywall, YouTube, PDF/DOCX/PPTX, Public GDoc)"]
        EXT --> CLEAN["Clean, Deduplicate (SHA-256), Quality Score, Attribute"]
        CLEAN --> CHUNK["Chunk With Page / Timestamp Metadata"]
        CHUNK --> EMB["Embed via AIProvider Interface"]
        EMB --> PGV[("PostgreSQL + pgvector (HNSW)")]
        CLEAN --> GEN["Generate Notes, Revision Sheet, Flowchart, Flashcards, Quiz, 2/5/10m Qs, Viva"]
        GEN --> VER["Grounding & Citation Verifier (Flags Uncertain Claims)"]
        VER --> PGV
    end

    API --> OBJ[("Private Object Storage (Cloudflare R2 / Local)")]
    API --> EXP["Export Service (PDF & DOCX)"]
    GEN --> AI["AIProvider (Gemini Default — Swappable)"]
    EMB --> AI
    API --> CACHE["Public Source Cache (Canonical URL + Hash)"]
```

---

## 🔄 Data Smart Drainage Pipeline

Samjho only ingests **legally accessible data** from official APIs and user uploads. No video downloading, no unofficial transcript scrapers, no login or paywall bypasses.

```mermaid
flowchart LR
    A["Input Link or File"] --> B["Validate (SSRF + Allowlist + File Magic Bytes)"]
    B --> C{"Source Type"}
    C -->|"Wikipedia"| C1["Official REST / MediaWiki API"]
    C -->|"Papers"| C2["arXiv, OpenAlex, Crossref & Unpaywall"]
    C -->|"YouTube"| C3["Data API v3 + Gemini Public URL or Transcript"]
    C -->|"Uploads"| C4["pypdf / pdfplumber / python-docx / python-pptx"]
    C1 --> D["Store URL, Licence & Fetch Date"]
    C2 --> D
    C3 --> D
    C4 --> D
    D --> E["Clean & Deduplicate (SHA-256 + Near-Dup)"]
    E --> F["Score Source Quality (0 to 100)"]
    F --> G["Chunk (Page / Timestamp) + Embed"]
    G --> H["Generate Artifacts & Flag Uncertain Claims"]
```

---

## 🎓 End-to-End Student Study Workflow

```mermaid
sequenceDiagram
    actor S as Student
    participant UI as Next.js UI
    participant API as FastAPI
    participant W as Worker & AIProvider
    participant DB as Postgres + pgvector

    S->>UI: 1. Paste link or upload file
    S->>UI: 2. Pick language (Hinglish default) & note style
    S->>UI: 3. Press "Make notes" (no sign-up needed)
    UI->>API: POST /api/v1/sources/ingest-url or /upload
    API->>DB: Save private source & enqueue job
    API-->>UI: Return job_id + SSE stream URL
    UI->>API: Subscribe GET /api/v1/jobs/{id}/events
    W->>DB: Extract, clean, chunk, embed, generate, verify
    W-->>UI: Stream honest progress steps
    UI-->>S: Open Study Workspace (Source + Notes + Citations)
    S->>UI: Click "Samajh nahi aaya" / Ask cited chat / Take Quiz
    UI->>API: Update mastery node (red/yellow/green) & Aura points
```

---

## 🎨 Themes

Every theme is a single token file ([schema.ts](frontend/src/themes/schema.ts)) — colors, fonts, motto, watermark, and particles swap cleanly with **zero component changes**.

<p align="center">
  <img src="docs/images/samjho-themes.jpg" alt="Samjho study desk themes: Espresso & Crema, Latte, Chat Style, and Candlelit Archive" width="100%" />
</p>

| Theme | Pack | Mode | Vibe |
| --- | --- | --- | --- |
| **Espresso & Crema** *(default)* | Core | Dark | Roasted coffee brown, crema gold accents, subtle steam wisps |
| **Latte** | Core | Light | Sunlit oat-milk canvas, caramel cocoa ink, calm daylight reading |
| **Chat Style** | Core | Dark | Clean thread-and-bubble surfaces, slate/violet accent (zero third-party branding) |
| **Grand Hall & Parchment** | Optional removable pack | Dark / Light | Candlelit stone & aged vellum tokens from the design reference |
| **Four Houses + Theme Quiz** | Optional removable pack | Dark | Crimson Hearth, Emerald Vault, Sapphire Tower, Honey Conservatory + 3-Q picker |

> The optional archive pack lives in an isolated directory ([frontend/src/themes/packs/hogwarts-pack](frontend/src/themes/packs/hogwarts-pack/)) with **no official logos, film images, music, or book text**. Toggle it off via `NEXT_PUBLIC_ENABLE_HOGWARTS_PACK=false` or delete the folder cleanly.

---

## 📚 Note Styles & Verified Origins

Every method credits its real origin — nothing invented:

| Style | Origin | Focus |
| --- | --- | --- |
| **Feynman** | Inspired by physicist Richard Feynman's plain-language explanation habit | Simple words first, spot gaps immediately |
| **Cornell** | Created by Prof. Walter Pauk at Cornell University (1940s–50s) | Cue questions, structured notes, tight summary |
| **Active Recall** | Cognitive psychology's *testing effect* (Abbott 1909, Gates 1917, Roediger & Karpicke 2006) | Self-test prompts over passive re-reading |
| **Spaced Repetition** | Ebbinghaus forgetting curve (1885), Leitner boxes (1972), SM-2 (1987) | Flashcard review intervals before you forget |
| **Kaizen Steps** | Japanese concept *Kaizen* (popularized by Masaaki Imai, 1986) | Small, calm daily study micro-steps |
| **Indian Revision** | Traditional oral recitation (*swadhyaya* / *shruti*–*smriti*), Q&A commentary, aloud teaching | Rhythmic recall chains & viva-style checks |

---

## 🗄 Database Schema

```mermaid
erDiagram
    USERS ||--o{ SOURCES : owns
    USERS ||--o{ STUDY_SETS : owns
    USERS ||--o{ QUIZ_ATTEMPTS : takes
    USERS ||--o{ AURA_EVENTS : earns
    USERS ||--o{ PYQ_PAPERS : uploads
    SOURCES ||--o{ SOURCE_CHUNKS : splits_into
    SOURCES ||--o{ JOBS : processed_by
    SOURCES ||--o{ STUDY_SETS : generates
    STUDY_SETS ||--o{ ARTIFACTS : contains
    STUDY_SETS ||--o{ STUDY_MAP_NODES : maps
    STUDY_SETS ||--o{ FLASHCARDS : includes
    STUDY_SETS ||--o{ QUESTIONS : includes
    STUDY_SETS ||--o{ CHAT_MESSAGES : cites
    STUDY_MAP_NODES ||--o{ QUIZ_ATTEMPTS : updates
```

See [docs/architecture.md](docs/architecture.md) for detailed column definitions and hard-deletion guarantees.

---

## 🛡 OSI Security Model

Samjho documents defence across all 7 OSI layers. Layers 1–3 are primarily managed by cloud hosting providers; Layers 4–7 are enforced by Samjho and its reverse proxy.

```mermaid
flowchart TB
    L7["L7 Application — Samjho: Argon2id, Rate Limits, SSRF Guard, Magic-Byte & Zip-Bomb Checks, ClamAV, Prompt-Injection Defence"]
    L6["L6 Presentation — Host + App: TLS 1.2+/1.3, HSTS, UTF-8, Output Encoding, CSP, Sanitized Mermaid/Markdown"]
    L5["L5 Session — App: HTTP-Only SameSite=Lax Secure Cookies, Guest Isolation, CSRF Tokens"]
    L4["L4 Transport — Host + Proxy: Connection Caps, Request Timeouts, Keep-Alive Limits"]
    L3["L3 Network — Host: Private DB/Storage Subnets, Firewalls, DDoS Mitigation"]
    L2["L2 Data Link — Host: Provider VLAN Isolation"]
    L1["L1 Physical — Host: Cloud Data-Center Security"]

    L7 --- L6 --- L5 --- L4 --- L3 --- L2 --- L1
```

- **Prompt-injection defence:** All extracted lecture/web text is treated strictly as untrusted data inside clear delimiters, generated without tool execution, validated against strict schemas, and checked by a grounding verifier.
- **Secrets & privacy:** Secrets live only in environment variables. Uploads are private by default and hard-deletable (`DELETE /api/v1/sources/{id}`).
- **Cyber Lab:** Educational, defence-only lessons and quizzes covering OSI layers, phishing detection, and web attacks.

---

## 🧱 Tech Stack, Licenses & Free Tiers

| Layer | Technology | License | Free-Tier Note |
| --- | --- | --- | --- |
| Frontend | Next.js 15, TypeScript, Tailwind CSS v4.0.9, Motion | MIT | Free on Vercel Hobby (non-commercial) |
| Visualizations | React Flow (`@xyflow/react`), Mermaid | MIT (core) | Free open-source cores |
| Backend | Python 3.11+, FastAPI, Pydantic v2 | MIT | Render / Fly free tier |
| Data & Vectors | PostgreSQL + `pgvector` | PostgreSQL License | Neon or Supabase free tier |
| Object Storage | Cloudflare R2 / S3-compatible (local in dev) | Apache-2.0 (MinIO) | R2 free tier: 10 GB storage, $0 egress |
| AI | Gemini API (`google-genai`) behind `AIProvider` | Apache-2.0 (SDK) | Free tier RPM/RPD limits; public YouTube URL supported (up to ~8 hrs/day) |
| Parsing | `pypdf`, `pdfplumber`, `python-docx`, `python-pptx` | BSD-3 / MIT | Pure Python |
| DevOps | Docker Compose, GitHub Actions | Free for OSS | Unlimited public repo CI minutes |

> **Transparency note:** On the Gemini API free tier, Google may use submitted prompts to improve models. Samjho surfaces this clearly in the UI before sending private uploads.

---

## 🖥 Six Screens

1. **Home (`/`)** — Floating pill nav, oversized ghost watermark, serif headline, 4 floating interactive cards (Research paper, Revision sheet, Flowchart, Flashcards), 3-step link/upload box, preset chips.
2. **Processing (`/processing/[jobId]`)** — Honest SSE progress steps with themed animation and retryable error recovery.
3. **Study Workspace (`/study/[setId]`)** — Source panel (left), tabs for Notes / Flowchart / Questions / Flashcards / Quiz (center), cited AI chatbot drawer (right).
4. **Library (`/library`)** — Saved notes, React Flow study map (red/yellow/green nodes), Aura points, streak, PYQ manager.
5. **Themes (`/themes`)** — Token-driven theme gallery with live preview and optional pack quiz.
6. **Cyber Lab (`/cyber-lab`)** — Defensive OSI, phishing, and web-security lessons and quizzes.

---

## 🗂 Repository Structure

```text
Samjho/
├── .github/workflows/ci.yml      # Frontend + backend CI checks
├── docs/
│   ├── images/                   # README banner, pipeline & theme visuals
│   ├── architecture.md
│   ├── data-drainage-policy.md
│   ├── security-osi.md
│   └── seo-strategy.md
├── frontend/                     # Next.js 15 + TypeScript + Tailwind v4
│   ├── src/
│   │   ├── app/                  # layout, page, robots.ts, sitemap.ts
│   │   ├── components/           # home/, layout/, providers/, ui/
│   │   ├── lib/                  # study-meta.ts, validators.ts
│   │   └── themes/               # schema, registry, core/, packs/hogwarts-pack/
│   └── tests/                    # Vitest + Testing Library
├── backend/                      # FastAPI + Pydantic v2
│   ├── app/                      # main.py, config.py, security/headers.py
│   └── tests/                    # pytest suite
├── docker-compose.yml            # frontend, backend, postgres(pgvector)
├── .env.example
├── CONTRIBUTING.md
└── LICENSE                       # MIT
```

---

## 🚀 Quick Start

### 1. Frontend (`http://localhost:3000`)
```bash
cd frontend
npm install
npm run dev
```

### 2. Backend (`http://localhost:8000`)
```bash
cd backend
uv sync --extra dev
uv run uvicorn app.main:app --reload --port 8000
```
*(If port `8000` is already in use on your machine, pass `--port 8001`.)*

### 3. Docker Compose
```bash
cp .env.example .env
docker compose up --build
```

### Running Tests
```bash
# Frontend
cd frontend
npm run typecheck
npm run lint
npm run test
npm run build

# Backend
cd backend
uv run ruff check app tests
uv run pytest -v
```

---

## 🗺 Roadmap

```mermaid
flowchart LR
    P1["Phase 1 (Done): Repo, Tokens, Home, FastAPI Skeleton, Tests"]
    P2["Phase 2: PDF & Wikipedia, pgvector, Gemini AI, Study Workspace, PDF/DOCX Export"]
    P3["Phase 3: YouTube, Research APIs, Cited RAG Chatbot, Mermaid Flowcharts"]
    P4["Phase 4: Quizzes, PYQs, React Flow Study Map, Teach-Back, Exam Night, Aura"]
    P5["Phase 5: Themes Gallery, Cyber Lab, SEO Guides, Security & 5-Student Testing"]

    P1 --> P2 --> P3 --> P4 --> P5
```

---

## 🤝 Contributing & License

Pull requests, accessibility audits, and theme token packs are welcome! Read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a PR.

Licensed under the [MIT License](LICENSE). Built for students first — free, open source, and ad-free.
