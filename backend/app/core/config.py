from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    app_name: str = "Urban Intelligence Platform"
    app_version: str = "1.0.0"
    debug: bool = False

    database_url: str = "postgresql://postgres:postgres@db:5432/urbanintel"
    redis_url: str = "redis://redis:6379/0"

    backend_cors_origins: str = "http://localhost:5173,http://localhost:3000"

    # Scoring config
    scoring_version: str = "1.0.0"
    score_invest_threshold: float = 0.65
    score_hold_threshold: float = 0.40

    class Config:
        env_file = ".env"
        extra = "ignore"


@lru_cache
def get_settings() -> Settings:
    return Settings()
