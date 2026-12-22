from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.security.headers import SecurityHeadersMiddleware


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="Open-source study engine API — Lecture in. Samajh out.",
        docs_url="/docs" if settings.environment != "production" else None,
        redoc_url=None,
    )

    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization", "X-CSRF-Token"],
    )

    @app.get("/api/v1/health", tags=["system"])
    async def health_check() -> dict[str, str]:
        return {
            "status": "ok",
            "service": settings.app_name,
            "version": settings.app_version,
            "ai_provider": settings.ai_provider,
            "phase": "1",
        }

    @app.get("/api/v1/themes", tags=["themes"])
    async def list_core_themes() -> dict[str, object]:
        return {
            "default": "espresso-crema",
            "core": ["espresso-crema", "latte", "chat-style"],
            "optional_packs": ["hogwarts-pack"],
        }

    return app


app = create_app()
