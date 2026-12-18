import os

from dotenv import load_dotenv

load_dotenv()


def database_settings() -> dict[str, str | int]:
    """Read settings at connection time so local and Compose hosts use the same code."""
    return {
        "host": os.getenv("DB_HOST", "127.0.0.1"),
        "port": int(os.getenv("DB_PORT", "5432")),
        "dbname": os.getenv("DB_NAME", "parking"),
        "user": os.getenv("DB_USER", "parking"),
        "password": os.getenv("DB_PASSWORD", ""),
        "connect_timeout": 3,
    }
