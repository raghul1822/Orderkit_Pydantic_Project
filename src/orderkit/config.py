"""Application settings loaded from environment variables and an optional .env file.

Every field maps to an environment variable with the ORDERKIT_ prefix.
For example, `debug` reads ORDERKIT_DEBUG.
"""

from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # model_config is the reserved name Pydantic reads for class-level settings.
    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="ORDERKIT_",
        extra="ignore",
    )

    debug: bool = False
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    database_url: str = "sqlite:///orders.db"

    # SecretStr hides the value in print() and logs. Call get_secret_value() to use it.
    openai_api_key: SecretStr | None = None
    openai_model: str = "gpt-4o-mini"
    request_timeout: int = Field(default=30, ge=1, le=300)


@lru_cache
def get_settings() -> Settings:
    """Load settings once per process. Tests can call Settings(_env_file=None) directly."""
    return Settings()
