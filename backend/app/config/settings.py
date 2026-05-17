"""Application settings loaded from environment variables."""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration."""

    llm_provider: str = "groq"
    model_name: str = "llama-3.3-70b-versatile"

    groq_api_key: str = ""
    gemini_api_key: str = ""

    log_level: str = "INFO"
    cors_origins: str = "*"

    # Timeouts (seconds) for outbound LLM calls
    llm_timeout: float = 20.0

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        protected_namespaces=("settings_",),
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
