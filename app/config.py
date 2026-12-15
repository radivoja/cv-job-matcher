# app/config.py
import logging
import sys
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# project root = two levels up from this file (app/config.py -> app -> root)
ENV_PATH = Path(__file__).resolve().parent.parent / ".env"


class Settings(BaseSettings):
    """App configuration, loaded from environment variables / the .env file."""
    openai_api_key: str
    openai_model: str = "gpt-4o-mini"
    llm_timeout: int = 60
    llm_max_retries: int = 3
    log_level: str = "INFO"

    model_config = SettingsConfigDict(env_file=ENV_PATH, env_file_encoding="utf-8")


settings = Settings()


def setup_logging() -> None:
    from app.logging_buffer import log_buffer

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)

    log_buffer.setFormatter(formatter)

    root = logging.getLogger("app")
    root.setLevel(settings.log_level.upper())
    root.addHandler(handler)
    root.addHandler(log_buffer)
    root.propagate = False