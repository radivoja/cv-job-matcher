# app/config.py
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

# project root = two levels up from this file (app/config.py -> app -> root)
ENV_PATH = Path(__file__).resolve().parent.parent / ".env"


class Settings(BaseSettings):
    """App configuration, loaded from environment variables / the .env file."""
    openai_api_key: str
    openai_model: str = "gpt-4o-mini"

    model_config = SettingsConfigDict(env_file=ENV_PATH, env_file_encoding="utf-8")


settings = Settings()