# Data Smart Drainage Intelligence System Policy

Samjho's ingestion pipeline collects **only legally accessible data** from allowed sources, cleans and scores it, and attributes every artifact.

## Permitted Sources & Official APIs
- **Wikipedia:** Official REST API / MediaWiki API with identifying `User-Agent` and CC BY-SA attribution.
- **Research papers:** Official **arXiv**, **OpenAlex**, **Crossref**, and **Unpaywall** APIs (open-access copies only; never bypass paywalls).
- **YouTube:** Official YouTube Data API v3 for metadata + officially supported **Gemini API public YouTube URL** input (free tier allows public videos only, capped daily duration). Fallback: user pastes or uploads a transcript (`.txt`, `.srt`, `.vtt`). **No video downloading and no unofficial transcript scrapers.**
- **Google Docs:** Publicly shared read-only links only, validated against allowlisted hosts and SSRF rules.
- **User uploads:** PDF (including large), DOCX, PPTX.

## Compliance & Quality Rules
- Respect `robots.txt`, site terms, licences, and rate limits with exponential backoff.
- Never bypass logins, paywalls, or anti-bot challenges.
- Always store `canonical_url`, `license`, `attribution`, `fetched_at`, and `content_hash`.
- Deduplicate exact (`SHA-256`) and near-duplicate chunks.
- Compute a transparent source quality score (`0–100`) and flag claims not supported by retrieved chunks as **uncertain / verify against source**.
