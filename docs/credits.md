# Credits & Media Licensing

## Ambient Music (`frontend/public/audio/theme.mp3`)
- The floating **Music** control in Samjho is **off by default**, never autoplays, and persists playback state across page navigation.
- Samjho's public MIT repository **does not bundle copyrighted film scores or trademarked audio**. The audio file attached during development could not be verified as open-licensed / royalty-free (it resembles a copyrighted orchestral celesta theme), so `frontend/public/audio/theme.mp3` is listed in `.gitignore`.
- **To enable ambient music locally:** place your own royalty-free or properly licensed MP3 at `frontend/public/audio/theme.mp3` and record its artist, source URL, and license below.

| Asset | Source / Artist | License | Bundled in Git? |
| --- | --- | --- | --- |
| `frontend/public/audio/theme.mp3` | User-supplied local track | Must be royalty-free or licensed by uploader | No (gitignored) |

## Typography
- **Cinzel**, **Cormorant Garamond**, **Lora**, and **Inter** — loaded via `next/font/google` under the **SIL Open Font License 1.1**.

## Data Sources (Official APIs Only)
- **Wikipedia** — MediaWiki / REST API, CC BY-SA 4.0 (attributed per source).
- **Document parsing & export** — `pypdf` (BSD-3), `python-docx` (MIT), `python-pptx` (MIT), `reportlab` (BSD-3).
