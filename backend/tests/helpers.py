from pathlib import Path

from app.config import Settings


def make_settings(**overrides: object) -> Settings:
    values: dict[str, object] = {
        "db_backend": "postgres",
        "database_url": "postgresql://unused",
        "openrouter_api_key": None,
        "openrouter_model": "test/model",
        "data_dir": Path("data"),
        "fixtures_dir": Path("fixtures"),
    }
    return Settings.model_validate(values | overrides)
