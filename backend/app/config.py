from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")

    db_backend: Literal["postgres", "supabase"]
    database_url: str
    test_database_url: str | None = None
    supabase_url: str | None = None
    supabase_key: str | None = None
    supabase_db_url: str | None = None
    openrouter_api_key: str | None = None
    openrouter_model: str
    data_dir: Path
    fixtures_dir: Path


@lru_cache
def get_settings() -> Settings:
    return Settings()
