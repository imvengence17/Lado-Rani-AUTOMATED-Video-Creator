"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "LADO RANI"
    APP_ENV: str = "development"
    DEBUG: bool = True
    SECRET_KEY: str = "ladorani-dev-secret-key-change-in-production-32b"
    ENCRYPTION_KEY: str = ""
    API_TOKEN: str = "ladorani-dev-token-change-in-production"

    # Database
    DATABASE_URL: str = "sqlite:///./storage/ladorani.db"

    # Redis & Celery
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/1"
    CELERY_TASK_ALWAYS_EAGER: bool = True

    # Storage & Uploads
    STORAGE_DIR: str = "./storage"
    MAX_UPLOAD_MB: int = 2048
    ALLOWED_VIDEO_EXTENSIONS: str = ".mp4,.mov,.mkv,.webm,.avi"
    ALLOWED_AUDIO_EXTENSIONS: str = ".mp3,.wav,.aac,.m4a,.flac,.ogg"

    # Hardware & FFmpeg
    USE_GPU_ACCELERATION: bool = False
    FFMPEG_PATH: str = ""
    FFPROBE_PATH: str = ""

    # AI Providers
    OPENAI_API_KEY: str = ""
    ANTHROPIC_API_KEY: str = ""
    GEMINI_API_KEY: str = ""
    OPENROUTER_API_KEY: str = ""
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    DEFAULT_AI_PROVIDER: str = "local_test"
    DEFAULT_MULTIMODAL_MODEL: str = "gemini-2.5-pro"
    DEFAULT_REASONING_MODEL: str = "gpt-4o"

    # Rate Limiting
    RATE_LIMIT_REQUESTS: int = 120
    RATE_LIMIT_WINDOW_SECONDS: int = 60

    @property
    def storage_path(self) -> Path:
        p = Path(self.STORAGE_DIR).resolve()
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def video_extensions(self) -> List[str]:
        return [ext.strip().lower() for ext in self.ALLOWED_VIDEO_EXTENSIONS.split(",") if ext.strip()]

    @property
    def audio_extensions(self) -> List[str]:
        return [ext.strip().lower() for ext in self.ALLOWED_AUDIO_EXTENSIONS.split(",") if ext.strip()]

    @property
    def max_upload_bytes(self) -> int:
        return self.MAX_UPLOAD_MB * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()
