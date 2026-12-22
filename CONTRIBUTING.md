# Contributing to Samjho

Thanks for helping keep **Samjho** open source, free, ad-free, and genuinely useful for students!

## Principles
1. **Students first:** Plain labels, accessible controls, fast loads, honest errors, zero dark patterns.
2. **Legal & ethical data only:** Use official APIs (Wikipedia, arXiv, OpenAlex, Crossref, Unpaywall, YouTube Data API / supported Gemini public YouTube URL input). Never add unofficial scrapers, paywall bypasses, or copyrighted logos/assets/text.
3. **Security by design:** Treat all external text as untrusted data (defend against XSS and prompt injection). Never commit API keys, `.env` files, or user uploads.
4. **Small, clear commits:** Use conventional prefixes (`feat:`, `fix:`, `docs:`, `test:`, `refactor:`).

## Local Setup

### Frontend
```bash
cd frontend
npm install
npm run dev
```

### Backend
```bash
cd backend
uv sync --extra dev
uv run uvicorn app.main:app --reload --port 8000
```

## Running Tests
```bash
# Frontend
cd frontend
npm run lint
npm test

# Backend
cd backend
uv run pytest
```

## Adding a New Theme
Add a single token file under `frontend/src/themes/core/` (conforming to `ThemeTokens` in `src/themes/schema.ts`) and register it in `src/themes/registry.ts`. No UI component edits are required.
