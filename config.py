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


def jwt_settings() -> dict[str, str | int]:
    """JWT 서명 키와 유효 시간. JWT_SECRET 은 .env 에만 두고 절대 커밋하지 않는다."""
    secret = os.getenv("JWT_SECRET", "")
    if len(secret) < 32:
        raise RuntimeError("JWT_SECRET 이 .env 에 없거나 32자보다 짧습니다.")
    return {
        "secret": secret,
        "algorithm": "HS256",
        "expire_minutes": int(os.getenv("JWT_EXPIRE_MINUTES", "480")),
    }
