from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # App
    environment: str = "development"
    secret_key: str = "change-me-in-production"
    log_level: str = "INFO"

    # Database
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/agentruntime"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # Supabase
    supabase_url: str = ""
    supabase_service_role_key: str = ""
    supabase_anon_key: str = ""

    # LLM
    anthropic_api_key: str = ""
    openai_api_key: str = ""
    default_model: str = "anthropic/claude-sonnet-4-6"
    cheap_model: str = "anthropic/claude-haiku-4-5"
    available_models: list[str] = [
        "anthropic/claude-sonnet-4-6",
        "anthropic/claude-haiku-4-5",
        "openai/gpt-4o-mini",
    ]

    # Sandbox
    sandbox_host: str = "http://localhost:8080"
    sandbox_pool_size: int = 2

    # Observability
    otel_exporter_otlp_endpoint: str = "http://localhost:4317"

    @property
    def is_production(self) -> bool:
        return self.environment == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
