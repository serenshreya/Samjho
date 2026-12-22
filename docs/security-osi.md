# Security Model Mapped to the OSI Layers

Samjho documents security responsibilities across all 7 OSI layers. Layers 1–3 are primarily handled by the hosting infrastructure; Samjho focuses on Layers 4–7.

| Layer | Name | Owner | Samjho Controls |
| --- | --- | --- | --- |
| L1 | Physical | Cloud host | Data-center physical security (Vercel, Render, Neon/Supabase, Cloudflare R2) |
| L2 | Data Link | Cloud host | Provider VLAN isolation & network segmentation |
| L3 | Network | Cloud host | Private DB/storage networking, firewalling, host DDoS protection |
| L4 | Transport | Host + Proxy + App | Connection limits, request/upload timeouts, keep-alive caps |
| L5 | Session | App + Host | Signed HTTP-only `SameSite=Lax` `Secure` cookies, guest session isolation, CSRF protection on cookie-authenticated mutations |
| L6 | Presentation | Host + App | TLS 1.2+/1.3 & HSTS, UTF-8 normalization, strict output encoding, Content-Security-Policy (CSP), sanitized Markdown/Mermaid SVG |
| L7 | Application | Samjho App | Argon2id password hashing, rate limits, strict Pydantic validation, SSRF guard on pasted URLs (scheme allowlist, DNS resolution check blocking private/loopback/link-local/metadata IPs, redirect cap), file magic-byte/MIME/size/zip-bomb checks, optional ClamAV scanning, **prompt-injection defence** (source text is untrusted data wrapped in delimiters, tool-less generation, schema-validated outputs, grounding verifier) |

## Data Privacy & Secrets
- All secrets live strictly in environment variables (never committed).
- User uploads are **private by default** and support hard deletion (`DELETE /api/v1/sources/{id}` removes DB rows, chunks, embeddings, and stored files).
- **Free-tier AI notice:** When running on the Gemini API free tier, Google may use submitted prompts to improve models; the UI informs students before sending private uploads.
