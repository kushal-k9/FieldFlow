"""Application settings, loaded from environment variables / .env file."""

from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    APP_NAME: str = "FieldFlow"
    ENVIRONMENT: str = "development"
    API_PREFIX: str = "/api"

    DATABASE_URL: str = "postgresql+psycopg://fieldflow:fieldflow@localhost:5433/fieldflow"

    # --- Auth ---
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 8  # one work shift

    CORS_ORIGINS: str = "http://localhost:5173"

    # --- Rate limiting (simple in-memory limiter) ---
    RATE_LIMIT_ENABLED: bool = True

    # --- AI: Groq (speech-to-text + LLM) ---
    GROQ_API_KEY: str | None = None
    GROQ_STT_MODEL: str = "whisper-large-v3-turbo"
    GROQ_LLM_MODEL: str = "openai/gpt-oss-120b"
    LLM_TEMPERATURE: float = 0.3

    # --- AI: text-to-speech ---
    TTS_PROVIDER: str = "kokoro"  # "kokoro" or "none" (browser speech fallback)
    KOKORO_VOICE: str = "af_heart"
    KOKORO_LANG_CODE: str = "a"  # "a" = American English

    # --- Voice agent ---
    MAX_AUDIO_BYTES: int = 10 * 1024 * 1024
    AGENT_HISTORY_LIMIT: int = 20
    AGENT_MAX_TOOL_ROUNDS: int = 5

    @field_validator("DATABASE_URL")
    @classmethod
    def use_psycopg_driver(cls, value: str) -> str:
        # Managed hosts such as Render hand out postgres:// or postgresql:// URLs.
        for prefix in ("postgres://", "postgresql://"):
            if value.startswith(prefix):
                return "postgresql+psycopg://" + value[len(prefix) :]
        return value

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
