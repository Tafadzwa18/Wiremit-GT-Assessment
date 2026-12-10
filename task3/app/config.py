"""Settings, read from environment variables only. Nothing secret lives in code."""

import os
from urllib.parse import quote_plus


def database_url() -> str:
    """DATABASE_URL wins if set; otherwise build one from DB_* variables."""
    url = os.getenv("DATABASE_URL")
    if url:
        return url

    user = quote_plus(os.getenv("DB_USER", "wiremit"))
    password = quote_plus(os.getenv("DB_PASSWORD", ""))
    host = os.getenv("DB_HOST", "localhost")
    port = os.getenv("DB_PORT", "5432")
    name = os.getenv("DB_NAME", "wiremit")
    return f"postgresql+psycopg://{user}:{password}@{host}:{port}/{name}"


def cors_origins() -> list[str]:
    """Comma-separated list of origins allowed to call the API from a browser."""
    raw = os.getenv("CORS_ORIGINS", "*")
    return [origin.strip() for origin in raw.split(",") if origin.strip()]
