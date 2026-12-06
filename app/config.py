"""12-Factor application configuration loaded from environment variables."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for the AutoPulse API service."""

    app_name: str = "autopulse-api"
    app_env: str = "local"
    log_level: str = "INFO"
    database_url: str = (
        "postgresql+psycopg://autopulse:autopulse_dev_password@postgres:5432/autopulse"
    )
    redis_url: str = "redis://redis:6379/0"
    webhook_timeout_seconds: float = 15.0
    auto_create_tables: bool = True

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
