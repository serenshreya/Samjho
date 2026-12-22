# Human-First SEO Strategy

Samjho writes **for students first, search engines second**. No keyword stuffing, no mass-produced thin pages.

## Indexing Policy
- **Index:** `/` (Home), `/themes`, `/cyber-lab` (and public defensive lesson pages), `/guides/[style]` (human-written explainers of Feynman, Cornell, Active Recall, Spaced Repetition, Kaizen, and Indian revision traditions).
- **Do NOT index (`noindex` + `robots.txt` Disallow):** `/processing/*`, `/study/*`, `/library/*`, `/api/*`, and any private user uploads or generated study sets.

## Technical SEO Foundations
- Semantic HTML5 (`<header>`, `<nav>`, `<main>`, `<section>`, `<article>`, `<footer>`, one `<h1>` per page).
- Clean per-page `metadata`, canonical URLs, and OpenGraph cards.
- Generated `sitemap.ts` and `robots.ts`.
- Honest structured data (JSON-LD: `WebApplication`, `LearningResource`, `FAQPage` only where genuine FAQs exist).
- Fast loading: SSR HTML, `next/font`, lazy-loaded heavy visualizations (React Flow, Mermaid, particle canvas).
