from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "AI Lead Generation API"
    APP_ENV: str = "development"
    DEBUG: bool = True
    PORT: int = 8000

    # Database: Defaults to PostgreSQL, configurable via DATABASE_URL
    DATABASE_URL: str = "postgresql+psycopg2://postgres:postgres@localhost:5432/leadgen_db"
    DATABASE_ECHO: bool = False

    # Security & CORS
    SECRET_KEY: str = "change-this-to-a-secure-random-secret-key-in-production"
    ADMIN_API_KEY: str = ""
    TRUSTED_PROXY_IPS: List[str] = []
    ALLOWED_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

    # External APIs
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"
    HUNTER_API_KEY: str = ""
    APOLLO_API_KEY: str = ""

    # Provider Quota Controls (Prevents accidental credit overruns)
    HUNTER_MAX_SEARCH_LEADS: int = 10
    APOLLO_MAX_SEARCH_LEADS: int = 10

    model_config = SettingsConfigDict(
        env_file="backend/.env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache()
def get_settings() -> Settings:
    """Cached settings singleton to avoid re-reading disk on each request."""
    return Settings()


settings = get_settings()
