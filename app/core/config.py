"""Centralised settings loaded from environment / .env file."""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Mongo
    MONGO_URI: str = "mongodb://localhost:27017"
    MONGO_DB: str = "surakshanetra"

    # Auth
    JWT_SECRET: str = "dev-secret-change-me"
    JWT_ALG: str = "HS256"
    JWT_EXPIRE_MIN: int = 60 * 24 * 7

    # CORS
    CORS_ORIGINS: str = "http://localhost:5173"

    # Risk engine
    RISK_THRESHOLD: float = 0.7
    RISK_SUSTAIN_FRAMES: int = 8
    WINDOW_SIZE: int = 50

    # ML
    MODEL_WEIGHTS_PATH: str = ""

    # Notifier
    NOTIFIER: str = "mock"
    NOTIFIER_WEBHOOK_URL: str = ""

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()