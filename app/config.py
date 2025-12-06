"""Configuration management for the restaurant dish recommender service."""

import os
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    google_places_api_key: str
    log_level: str = "INFO"
    max_reviews_limit: int = 500
    default_max_reviews: int = 100

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )


def get_settings() -> Settings:
    """Get application settings.

    Returns:
        Settings instance with loaded configuration.

    Raises:
        ValueError: If required environment variables are missing.
    """
    return Settings()
