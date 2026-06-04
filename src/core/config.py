from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "Intelligent Aircraft Monitoring System"
    app_version: str = "0.1.0"
    debug: bool = Field(default=False, validation_alias="APP_DEBUG")
    api_prefix: str = "/api"
    secret_key: str = Field(
        default="dev-change-me-aircraft-monitoring-secret",
        validation_alias="APP_SECRET_KEY",
    )
    access_token_expire_minutes: int = 60 * 8

    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "aircraft_monitoring"
    postgres_user: str = "postgres"
    postgres_password: str = "postgres"

    cors_origins: list[str] = Field(default_factory=lambda: ["*"])

    gigachat_api_key: str | None = None
    gigachat_model: str | None = None
    gigachat_scope: str | None = None
    gigachat_base_url: str | None = None
    gigachat_auth_url: str | None = None
    gigachat_timeout_seconds: int = 30
    gigachat_verify_ssl: bool = True

    @property
    def database_url(self) -> str:
        return (
            f"postgresql+psycopg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def async_database_url(self) -> str:
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
