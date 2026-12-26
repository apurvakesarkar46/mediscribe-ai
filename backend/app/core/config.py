"""Application configuration validated via Pydantic Settings."""
from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Environment-driven settings for MediScribe AI."""

    model_config = SettingsConfigDict(
        env_file=(".env", str(BASE_DIR.parent / ".env"), str(BASE_DIR / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "MediScribe AI"
    APP_ENV: str = "development"
    DEBUG: bool = True
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Database
    DATABASE_URL: str = f"sqlite:///{BASE_DIR / 'mediscribe.db'}"

    # Security / JWT
    JWT_SECRET_KEY: str = Field(
        default="dev-only-mediscribe-secret-change-in-production-9f8e7d6c5b4a",
        min_length=16,
    )
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Rate Limiting
    LOGIN_MAX_ATTEMPTS: int = 5
    LOGIN_WINDOW_SECONDS: int = 300
    RATE_LIMIT_PER_MINUTE: int = 120

    # CORS
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"

    # Storage paths (kept outside publicly served static directories)
    AUDIO_STORAGE_PATH: str = str(BASE_DIR / "storage" / "audio")
    REPORT_STORAGE_PATH: str = str(BASE_DIR / "storage" / "reports")
    MAX_AUDIO_SIZE_MB: int = 50
    MAX_AUDIO_DURATION_SECONDS: int = 3600

    # Speech Recognition
    ASR_PROVIDER: str = "auto"  # auto | faster-whisper | whisper | local-demo
    WHISPER_MODEL_SIZE: str = "small"
    DEFAULT_LANGUAGE: str = "en"

    # LLM Configuration
    LLM_PROVIDER: str = "local-extractive"  # local-extractive | openai | gemini | anthropic | ollama
    LLM_API_KEY: str = ""
    LLM_MODEL: str = "gpt-4o-mini"
    LLM_BASE_URL: str = ""
    LLM_TIMEOUT_SECONDS: int = 45

    # Chatbot
    CHATBOT_ENABLED: bool = True
    CHATBOT_MAX_HISTORY: int = 20

    @field_validator("APP_ENV")
    @classmethod
    def validate_app_env(cls, value: str) -> str:
        allowed = {"development", "testing", "staging", "production"}
        val = value.lower().strip()
        if val not in allowed:
            raise ValueError(f"APP_ENV must be one of {sorted(allowed)}")
        return val

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def is_production(self) -> bool:
        return self.APP_ENV == "production"

    @property
    def max_audio_size_bytes(self) -> int:
        return self.MAX_AUDIO_SIZE_MB * 1024 * 1024

    def ensure_storage_dirs(self) -> None:
        Path(self.AUDIO_STORAGE_PATH).mkdir(parents=True, exist_ok=True)
        Path(self.REPORT_STORAGE_PATH).mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    if settings.is_production and "dev-only" in settings.JWT_SECRET_KEY:
        raise RuntimeError(
            "Insecure default JWT_SECRET_KEY cannot be used in production."
        )
    settings.ensure_storage_dirs()
    return settings
