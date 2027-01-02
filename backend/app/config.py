"""Settings, read from environment variables or backend/.env."""

from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        extra="ignore",
        # Keep passwords out of the error shown when a setting is missing.
        hide_input_in_errors=True,
    )

    database_url: str
    frontend_origin: str
    # Needed only by the tests and by seed.py, so the API starts without them.
    test_database_url: str | None = None
    seed_staff_password: SecretStr | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()
