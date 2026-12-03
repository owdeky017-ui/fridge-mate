"""Application configuration loaded from environment variables."""

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


class Settings:
    app_host: str = os.getenv("APP_HOST", "0.0.0.0")
    app_port: int = int(os.getenv("APP_PORT", "8000"))

    raw_db_path: str = os.getenv("DATABASE_PATH", "fridgemate.db")
    database_path: Path = (
        Path(raw_db_path)
        if Path(raw_db_path).is_absolute()
        else BASE_DIR / raw_db_path
    )

    cors_origins: list[str] = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        ).split(",")
        if origin.strip()
    ]

    ai_base_url: str = os.getenv(
        "AI_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai"
    ).rstrip("/")
    ai_model: str = os.getenv("AI_MODEL", "gemini-2.5-flash")
    ai_api_key: str = os.getenv("AI_API_KEY", "").strip()


settings = Settings()
