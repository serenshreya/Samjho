from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.ai.gemini_provider import GeminiProvider
from app.ai.provider import LLMProvider
from app.api.v1.jobs import router as jobs_router
from app.config import Settings, get_settings
from app.db.session import Database
from app.ingestion.youtube import YouTubeIngestionClient
from app.pipeline.runner import StudyPipelineRunner
from app.queue.manager import JobQueueService
from app.security.headers import SecurityHeadersMiddleware


def create_app(
    *,
    settings: Settings | None = None,
    database: Database | None = None,
    provider: LLMProvider | None = None,
    youtube_client: YouTubeIngestionClient | None = None,
    resolve_dns: bool = True,
    dns_resolver=None,
) -> FastAPI:
    cfg = settings or get_settings()
    db = database or Database(cfg.database_url)
    db.create_all()

    ai_provider = provider or GeminiProvider(
        api_key=cfg.gemini_api_key,
        model=cfg.gemini_model,
        embed_model=cfg.gemini_embed_model,
        timeout_seconds=cfg.llm_timeout_seconds,
        enable_youtube_url=cfg.enable_gemini_youtube_url,
        max_context_tokens=cfg.llm_max_context_tokens,
        map_chunk_tokens=cfg.llm_map_chunk_tokens,
    )
    yt_client = youtube_client or YouTubeIngestionClient(
        api_key=cfg.youtube_data_api_key,
        oauth_access_token=cfg.youtube_oauth_access_token,
        timeout_seconds=cfg.http_timeout_seconds,
        enable_provider_url_mode=cfg.enable_gemini_youtube_url,
    )
    queue = JobQueueService(cfg)
    runner = StudyPipelineRunner(
        db=db,
        settings=cfg,
        queue=queue,
        youtube_client=yt_client,
        provider=ai_provider,
    )

    app = FastAPI(
        title=cfg.app_name,
        version=cfg.app_version,
        description="Open-source study engine API — Lecture in. Samajh out.",
        docs_url="/docs" if cfg.environment != "production" else None,
        redoc_url=None,
    )

    app.state.settings = cfg
    app.state.db = db
    app.state.queue = queue
    app.state.provider = ai_provider
    app.state.youtube_client = yt_client
    app.state.runner = runner
    app.state.resolve_dns = resolve_dns
    app.state.dns_resolver = dns_resolver

    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization", "X-CSRF-Token", "Idempotency-Key", "Last-Event-ID"],
    )

    app.include_router(jobs_router)

    @app.get("/api/v1/health", tags=["system"])
    async def health_check() -> dict[str, str]:
        return {
            "status": "ok",
            "service": cfg.app_name,
            "version": cfg.app_version,
            "ai_provider": ai_provider.name,
            "phase": "2-patch",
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
