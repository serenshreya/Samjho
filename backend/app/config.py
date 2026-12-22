from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed environment configuration (no hardcoded secrets)."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Samjho API"
    app_version: str = "0.2.0"
    environment: str = "development"
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Persistence (PostgreSQL + pgvector in prod; SQLite path supported for local/tests)
    database_url: str = "sqlite:///./storage/samjho_dev.db"
    public_cache_ttl_seconds: int = 86400

    # Security & limits
    max_upload_mb: int = 50
    max_pdf_pages: int = 300
    max_zip_expansion_ratio: int = 100
    rate_limit_per_minute: int = 30

    # Job queue & timeouts
    job_max_attempts: int = 3
    job_backoff_base_seconds: float = 0.5
    job_backoff_max_seconds: float = 30.0
    job_lease_seconds: int = 60
    job_wall_clock_timeout_seconds: float = 180.0
    prompt_version: str = "v1.0.0"

    # External APIs (official APIs only)
    youtube_data_api_key: str = ""
    youtube_oauth_access_token: str = ""
    http_timeout_seconds: float = 12.0

    # AI Provider
    ai_provider: str = "gemini"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    gemini_embed_model: str = "text-embedding-004"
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
