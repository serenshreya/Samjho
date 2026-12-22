from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import quote, unquote, urlparse

import httpx

from app.domain.errors import ErrorCode, SamjhoDomainError
from app.ingestion.transcripts import TranscriptSegment
from app.security.ssrf import DnsResolver, assert_host_safe, default_dns_resolver


@dataclass(frozen=True)
class WikipediaArticle:
    title: str
    canonical_url: str
    segments: list[TranscriptSegment]
    license: str = "CC BY-SA 4.0"
    attribution: str = ""


class WikipediaClient:
    """Official Wikipedia REST + MediaWiki API client (respects User-Agent & CC BY-SA)."""

    def __init__(
        self,
        *,
        user_agent: str,
        timeout_seconds: float = 12.0,
        http_client: httpx.AsyncClient | None = None,
        resolver: DnsResolver = default_dns_resolver,
        resolve_dns: bool = True,
    ) -> None:
        self.user_agent = user_agent
        self.timeout_seconds = timeout_seconds
        self._http_client = http_client
        self.resolver = resolver
        self.resolve_dns = resolve_dns

    async def fetch_article(self, canonical_url: str) -> WikipediaArticle:
        parsed = urlparse(canonical_url)
        host = (parsed.hostname or "en.wikipedia.org").lower()
        if not (host == "wikipedia.org" or host.endswith(".wikipedia.org")):
            raise SamjhoDomainError(
                ErrorCode.INVALID_URL,
                "Expected a wikipedia.org article link.",
                retryable=False,
                http_status=400,
            )
        assert_host_safe(host, resolver=self.resolver, resolve_dns=self.resolve_dns)

        if "/wiki/" in parsed.path:
            raw_title = parsed.path.split("/wiki/", 1)[1]
        else:
            raw_title = parsed.path.strip("/")
        title = unquote(raw_title).replace("_", " ").strip()
        if not title:
            raise SamjhoDomainError(
                ErrorCode.INVALID_URL,
                "Wikipedia link is missing an article title.",
                hint="Paste a full article link such as https://en.wikipedia.org/wiki/OSI_model.",
                http_status=400,
            )

        timeout = httpx.Timeout(self.timeout_seconds)
        owns_client = self._http_client is None
        client = self._http_client or httpx.AsyncClient(timeout=timeout, follow_redirects=False)
        headers = {"User-Agent": self.user_agent}
        try:
            api_url = f"https://{host}/w/api.php"
            try:
                resp = await client.get(
                    api_url,
                    params={
                        "action": "query",
                        "prop": "extracts",
                        "explaintext": "1",
                        "redirects": "1",
                        "format": "json",
                        "titles": title,
                    },
                    headers=headers,
                    timeout=timeout,
                )
            except httpx.TimeoutException as exc:
                raise SamjhoDomainError(
                    ErrorCode.PROVIDER_TIMEOUT,
                    "Timed out reaching the Wikipedia API.",
                    hint="Retry in a moment.",
                    retryable=True,
                    http_status=504,
                ) from exc

            if resp.status_code == 429:
                raise SamjhoDomainError(
                    ErrorCode.QUOTA_EXCEEDED,
                    "Wikipedia API rate limit reached.",
                    hint="Wait a few seconds and retry.",
                    retryable=True,
                    http_status=429,
                )
            if resp.status_code != 200:
                raise SamjhoDomainError(
                    ErrorCode.INVALID_URL,
                    f"Wikipedia API returned HTTP {resp.status_code}.",
                    retryable=resp.status_code >= 500,
                    http_status=400,
                )

            pages = (resp.json().get("query") or {}).get("pages") or {}
            page = next(iter(pages.values()), None)
            if not page or "missing" in page or not str(page.get("extract", "")).strip():
                raise SamjhoDomainError(
                    ErrorCode.TRANSCRIPT_UNAVAILABLE,
                    f"No Wikipedia article text found for '{title}'.",
                    hint="Check the article title or paste the text directly.",
                    retryable=True,
                    http_status=404,
                )

            resolved_title = str(page.get("title") or title)
            extract = str(page["extract"]).strip()
            paragraphs = [p.strip() for p in extract.split("\n\n") if p.strip()]
            segments = [
                TranscriptSegment(text=p, page_num=idx // 4 + 1)
                for idx, p in enumerate(paragraphs)
            ]
            resolved_url = f"https://{host}/wiki/{quote(resolved_title.replace(' ', '_'))}"
            return WikipediaArticle(
                title=resolved_title,
                canonical_url=resolved_url,
                segments=segments,
                license="CC BY-SA 4.0",
                attribution=f"Wikipedia contributors — {resolved_title} ({resolved_url})",
            )
        finally:
            if owns_client:
                await client.aclose()
