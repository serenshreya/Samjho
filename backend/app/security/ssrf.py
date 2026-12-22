from __future__ import annotations

import ipaddress
import re
import socket
from collections.abc import Callable
from dataclasses import dataclass
from urllib.parse import parse_qs, urlparse

from app.domain.errors import ErrorCode, SamjhoDomainError

YOUTUBE_VIDEO_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")
YOUTUBE_HOSTS = frozenset(
    {
        "youtube.com",
        "www.youtube.com",
        "m.youtube.com",
        "music.youtube.com",
        "youtu.be",
        "www.youtu.be",
        "youtube-nocookie.com",
        "www.youtube-nocookie.com",
    }
)

BLOCKED_HOSTNAMES = frozenset(
    {
        "localhost",
        "localhost.localdomain",
        "metadata.google.internal",
        "metadata",
    }
)

CGNAT_NETWORK = ipaddress.ip_network("100.64.0.0/10")

DnsResolver = Callable[[str], list[str]]


@dataclass(frozen=True)
class NormalizedSource:
    source_type: str  # "youtube" | "wikipedia" | "arxiv" | "gdoc" | "web"
    canonical_url: str
    hostname: str
    external_id: str | None = None
    pinned_ips: tuple[str, ...] = ()


def default_dns_resolver(hostname: str) -> list[str]:
    """Resolve all IPv4/IPv6 addresses for a host."""
    infos = socket.getaddrinfo(hostname, None, proto=socket.IPPROTO_TCP)
    ips: list[str] = []
    for info in infos:
        sockaddr = info[4]
        if sockaddr:
            ip_str = str(sockaddr[0])
            if ip_str not in ips:
                ips.append(ip_str)
    return ips


def _is_disallowed_ip(ip_str: str) -> bool:
    try:
        addr = ipaddress.ip_address(ip_str)
    except ValueError:
        return True

    if isinstance(addr, ipaddress.IPv6Address) and addr.ipv4_mapped is not None:
        addr = addr.ipv4_mapped

    if (
        addr.is_private
        or addr.is_loopback
        or addr.is_link_local
        or addr.is_multicast
        or addr.is_reserved
        or addr.is_unspecified
    ):
        return True

    return bool(isinstance(addr, ipaddress.IPv4Address) and addr in CGNAT_NETWORK)


def assert_host_safe(
    hostname: str,
    *,
    resolver: DnsResolver = default_dns_resolver,
    resolve_dns: bool = True,
) -> tuple[str, ...]:
    """Reject local, metadata, private-IP, and DNS-rebinding hosts."""
    host = hostname.strip().rstrip(".").lower()
    if not host:
        raise SamjhoDomainError(
            ErrorCode.INVALID_URL,
            "URL is missing a hostname.",
            hint="Paste a complete link starting with https://.",
            http_status=400,
        )

    if host in BLOCKED_HOSTNAMES or host.endswith((".local", ".internal")):
        raise SamjhoDomainError(
            ErrorCode.SSRF_BLOCKED,
            "Private or local network hostnames are blocked for security.",
            hint="Use a public URL (YouTube, Wikipedia, arXiv, or public Google Doc).",
            http_status=400,
        )

    # Reject literal IP addresses targeting private/reserved space immediately
    try:
        ipaddress.ip_address(host.strip("[]"))
    except ValueError:
        pass
    else:
        if _is_disallowed_ip(host.strip("[]")):
            raise SamjhoDomainError(
                ErrorCode.SSRF_BLOCKED,
                "Private, loopback, or metadata IP addresses are blocked.",
                hint="Paste a public web URL instead of an internal IP address.",
                http_status=400,
            )
        return (host.strip("[]"),)

    if not resolve_dns:
        return ()

    try:
        resolved_ips = resolver(host)
    except OSError as exc:
        raise SamjhoDomainError(
            ErrorCode.INVALID_URL,
            f"Could not resolve host '{host}'.",
            hint="Check the URL spelling and your network connection, then retry.",
            http_status=400,
        ) from exc

    if not resolved_ips:
        raise SamjhoDomainError(
            ErrorCode.INVALID_URL,
            f"Host '{host}' did not resolve to any address.",
            hint="Verify the link opens in your browser and try again.",
            http_status=400,
        )

    # Reject if ANY resolved address is private/loopback/link-local (DNS-rebinding guard)
    for ip_str in resolved_ips:
        if _is_disallowed_ip(ip_str):
            raise SamjhoDomainError(
                ErrorCode.SSRF_BLOCKED,
                "The target link resolved to a restricted internal IP address.",
                hint="Only publicly routable URLs are allowed.",
                http_status=400,
            )

    return tuple(resolved_ips)


def extract_youtube_video_id(parsed_url) -> str | None:
    """Strictly parse YouTube video ID from watch, youtu.be, Shorts, embed, or live URLs."""
    host = parsed_url.hostname.lower() if parsed_url.hostname else ""
    path_parts = [part for part in parsed_url.path.split("/") if part]

    video_id: str | None = None
    if host in {"youtu.be", "www.youtu.be"}:
        if path_parts:
            video_id = path_parts[0]
    elif host in YOUTUBE_HOSTS:
        if parsed_url.path == "/watch":
            qs = parse_qs(parsed_url.query)
            values = qs.get("v")
            if values:
                video_id = values[0]
        elif len(path_parts) >= 2 and path_parts[0] in {"shorts", "embed", "live", "v"}:
            video_id = path_parts[1]

    if video_id and YOUTUBE_VIDEO_ID_RE.match(video_id):
        return video_id
    return None


def normalize_and_validate_url(
    raw_url: str,
    *,
    resolver: DnsResolver = default_dns_resolver,
    resolve_dns: bool = True,
) -> NormalizedSource:
    """Normalize source URLs and enforce SSRF & DNS-rebinding protection before any request."""
    value = raw_url.strip()
    if not value:
        raise SamjhoDomainError(
            ErrorCode.INVALID_URL,
            "Please paste a valid URL.",
            hint="Supported links include YouTube, Wikipedia, arXiv, and public Google Docs.",
            http_status=400,
        )

    if "://" not in value:
        raise SamjhoDomainError(
            ErrorCode.INVALID_URL,
            "URL must start with https:// or http://.",
            hint="Copy the full address bar link and try again.",
            http_status=400,
        )

    try:
        parsed = urlparse(value)
    except ValueError as exc:
        raise SamjhoDomainError(
            ErrorCode.INVALID_URL,
            "Malformed URL.",
            hint="Check for stray spaces or characters in the pasted link.",
            http_status=400,
        ) from exc

    if parsed.scheme.lower() not in {"http", "https"}:
        raise SamjhoDomainError(
            ErrorCode.INVALID_URL,
            "Only http:// and https:// URLs are allowed.",
            hint="Remove custom schemes like file://, javascript:, or ftp://.",
            http_status=400,
        )

    if parsed.username or parsed.password:
        raise SamjhoDomainError(
            ErrorCode.INVALID_URL,
            "URLs containing embedded credentials are not allowed.",
            hint="Remove username/password tokens from the URL.",
            http_status=400,
        )

    hostname = (parsed.hostname or "").lower()
    pinned_ips = assert_host_safe(hostname, resolver=resolver, resolve_dns=resolve_dns)

    if hostname in YOUTUBE_HOSTS:
        video_id = extract_youtube_video_id(parsed)
        if not video_id:
            raise SamjhoDomainError(
                ErrorCode.INVALID_URL,
                "Could not extract a valid 11-character YouTube video ID.",
                hint="Paste a single video link (watch?v=, youtu.be/, or /shorts/) rather than a bare playlist or channel.",
                http_status=400,
            )
        # Strip playlists (list=), index, tracking params -> canonical single-video URL
        return NormalizedSource(
            source_type="youtube",
            canonical_url=f"https://www.youtube.com/watch?v={video_id}",
            hostname="www.youtube.com",
            external_id=video_id,
            pinned_ips=pinned_ips,
        )

    if hostname.endswith(".wikipedia.org") or hostname == "wikipedia.org":
        canonical = f"https://{hostname}{parsed.path}".rstrip("/")
        return NormalizedSource(
            source_type="wikipedia",
            canonical_url=canonical,
            hostname=hostname,
            external_id=parsed.path.rsplit("/", 1)[-1] or None,
            pinned_ips=pinned_ips,
        )

    if hostname.endswith("arxiv.org"):
        canonical = f"https://{hostname}{parsed.path}".rstrip("/")
        return NormalizedSource(
            source_type="arxiv",
            canonical_url=canonical,
            hostname=hostname,
            external_id=parsed.path.rsplit("/", 1)[-1] or None,
            pinned_ips=pinned_ips,
        )

    if hostname == "docs.google.com":
        canonical = f"https://docs.google.com{parsed.path}".rstrip("/")
        return NormalizedSource(
            source_type="gdoc",
            canonical_url=canonical,
            hostname=hostname,
            pinned_ips=pinned_ips,
        )

    # Strip fragment and keep normalized public web URL
    query = f"?{parsed.query}" if parsed.query else ""
    canonical = f"{parsed.scheme.lower()}://{hostname}{parsed.path}{query}"
    return NormalizedSource(
        source_type="web",
        canonical_url=canonical,
        hostname=hostname,
        pinned_ips=pinned_ips,
    )
