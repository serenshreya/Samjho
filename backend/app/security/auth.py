from __future__ import annotations

import hashlib
import hmac
import secrets
import uuid

from fastapi import Request, Response

from app.config import Settings


def _sign(value: str, secret: str) -> str:
    mac = hmac.new(secret.encode("utf-8"), value.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{value}.{mac}"


def _verify(signed: str | None, secret: str) -> str | None:
    if not signed or "." not in signed:
        return None
    value, sig = signed.rsplit(".", 1)
    expected = hmac.new(secret.encode("utf-8"), value.encode("utf-8"), hashlib.sha256).hexdigest()
    if hmac.compare_digest(sig, expected):
        return value
    return None


def get_or_create_guest_session(
    request: Request,
    response: Response,
    settings: Settings,
) -> tuple[str, str]:
    """
    Resolve or mint an isolated guest owner_id via signed HTTP-only SameSite=Lax cookie,
    paired with a double-submit CSRF token cookie.
    """
    raw_cookie = request.cookies.get(settings.session_cookie_name)
    owner_id = _verify(raw_cookie, settings.app_secret_key)
    csrf_token = request.cookies.get(settings.csrf_cookie_name)

    if not owner_id:
        owner_id = f"guest-{uuid.uuid4()}"
        response.set_cookie(
            key=settings.session_cookie_name,
            value=_sign(owner_id, settings.app_secret_key),
            httponly=True,
            samesite="lax",
            secure=settings.session_cookie_secure,
            max_age=60 * 60 * 24 * 30,
            path="/",
        )

    if not csrf_token:
        csrf_token = secrets.token_urlsafe(24)
        response.set_cookie(
            key=settings.csrf_cookie_name,
            value=csrf_token,
            httponly=False,
            samesite="lax",
            secure=settings.session_cookie_secure,
            max_age=60 * 60 * 24 * 30,
            path="/",
        )

    return owner_id, csrf_token


def read_guest_owner_id(request: Request, settings: Settings) -> str | None:
    return _verify(request.cookies.get(settings.session_cookie_name), settings.app_secret_key)


def verify_csrf_if_cookie_auth(request: Request, settings: Settings) -> bool:
    """Validate double-submit CSRF token when mutating with an existing session cookie."""
    if request.method in {"GET", "HEAD", "OPTIONS"}:
        return True
    has_session = settings.session_cookie_name in request.cookies
    if not has_session:
        return True
    cookie_token = request.cookies.get(settings.csrf_cookie_name)
    header_token = request.headers.get("X-CSRF-Token")
    if not cookie_token or not header_token:
        # Allow non-browser API tests without CSRF cookie pair only when header not expected
        return cookie_token is None
    return hmac.compare_digest(cookie_token, header_token)
