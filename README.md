# Samjho

**Lecture in. Samajh out.**  
An open-source, free, ad-free study engine that turns lectures, links, and documents into easy, detailed exam notes — in **Hinglish** (default), English, Hindi, and more.

- Open source (**MIT License**)
- Free forever — no subscriptions, no ads
- 3-step first try: **Paste or upload → Pick language → Make notes** (no sign-up needed)

## Core Features (Roadmap)
- **Inputs:** YouTube (public official URL or transcript), Wikipedia, arXiv/research links, public Google Docs, PDF (including large), DOCX, PPTX.
- **Outputs:** Detailed notes, revision sheet, flowcharts (Mermaid), flashcards (3D flip + spaced repetition), quizzes, 2/5/10-mark exam answers, viva questions.
- **Note Styles (with accurate origins):** Feynman, Cornell, Active Recall, Spaced Repetition, Kaizen-inspired micro-steps, and Indian revision traditions (*swadhyaya* / oral recitation).
- **Learning Tools:** Source-grounded AI chatbot with page/timestamp citations, *"Samajh nahi aaya"* simpler re-explanations, React Flow study map (red/yellow/green mastery), Exam Night mode, Teach-Back gap finder, Aura points & streaks, College/Department PYQs (uploaded or officially published; predictions explicitly labeled **Predicted**).
- **Themes:** Token-driven themes — **Espresso & Crema** (default), **Latte**, **Chat Style** (no third-party branding), plus an optional isolated **Archive/House Pack** (`src/themes/packs/hogwarts-pack/`, zero official logos, film images, music, or book text).
- **Calm Mode & Accessibility:** Respects `prefers-reduced-motion`, keyboard accessible, high-contrast tokens, one-click Calm Mode toggle.
- **Cyber Lab:** Defensive, educational lessons on OSI layers, phishing detection, and web security with quizzes.
- **Export:** PDF and DOCX.

## Build Phases
- [x] Architecture plan, OSI security model, Data Smart Drainage design
- [ ] **Phase 1:** Repo setup, design tokens, Home screen, FastAPI skeleton, initial tests
- [ ] **Phase 2:** PDF & Wikipedia → Notes + PDF/DOCX export
- [ ] **Phase 3:** YouTube, research links, RAG chatbot, Mermaid flowcharts
- [ ] **Phase 4:** Quizzes, PYQs, React Flow study map, Teach-Back, Exam Night mode, Aura points
- [ ] **Phase 5:** Themes gallery, Cyber Lab, SEO pages, full security & accessibility review

## Quick Start

### Frontend (`frontend/`)
```bash
cd frontend
npm install
npm run dev
```

### Backend (`backend/`)
```bash
cd backend
uv sync --extra dev
uv run uvicorn app.main:app --reload --port 8000
```

### Docker Compose
```bash
cp .env.example .env
docker compose up --build
```

## Documentation
- [Architecture](docs/architecture.md)
- [OSI Security Model](docs/security-osi.md)
- [Data Smart Drainage Policy](docs/data-drainage-policy.md)
- [Human-First SEO Strategy](docs/seo-strategy.md)

## License
[MIT](LICENSE)
