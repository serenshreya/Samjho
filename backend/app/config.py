from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed environment configuration (no hardcoded secrets)."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Samjho API"
    app_version: str = "0.2.0"
    environment: str = "development"
    app_secret_key: str = "dev-only-change-in-production"
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Guest session & security cookies
    session_cookie_name: str = "samjho_session"
    csrf_cookie_name: str = "samjho_csrf"
    session_cookie_secure: bool = False
    enable_hsts: bool = False

    # Persistence (PostgreSQL + pgvector in prod; SQLite path supported for local/tests)
    database_url: str = "sqlite:///./storage/samjho_dev.db"
    public_cache_ttl_seconds: int = 86400

    # Private object storage (local disk in dev; S3/R2 in prod)
    storage_backend: str = "local"
    local_storage_path: str = "./storage/uploads"

    # Security & limits
    max_upload_mb: int = 50
    max_pdf_pages: int = 300
    max_zip_expansion_ratio: int = 100
    rate_limit_per_minute: int = 30
    clamav_host: str = ""
    clamav_port: int = 3310

    # Job queue & timeouts
    job_max_attempts: int = 3
    job_backoff_base_seconds: float = 0.5
    job_backoff_max_seconds: float = 30.0
    job_lease_seconds: int = 60
    job_wall_clock_timeout_seconds: float = 180.0
    prompt_version: str = "v1.0.0"

    # External APIs (official APIs only)
    user_agent: str = "Samjho/0.2 (https://github.com/serenshreya/Samjho; open-source student tool)"
    youtube_data_api_key: str = ""
    youtube_oauth_access_token: str = ""
    http_timeout_seconds: float = 12.0

    # AI Provider (verified current Google Gemini API model IDs)
    ai_provider: str = "gemini"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"
    gemini_embed_model: str = "gemini-embedding-2"
    gemini_embed_dim: int = 768
    enable_gemini_youtube_url: bool = False
    llm_timeout_seconds: float = 30.0
    llm_max_context_tokens: int = 24000
    llm_map_chunk_tokens: int = 3500

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
