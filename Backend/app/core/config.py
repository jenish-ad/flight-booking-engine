import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel, EmailStr, HttpUrl, SecretStr

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseModel):
    database_url: str

    secret_key: SecretStr
    algorithm: str
    access_token_expire_minutes: int

    mail_username: str
    mail_password: SecretStr
    mail_from: EmailStr
    mail_server: str
    mail_port: int

    duffel_access_token: SecretStr = SecretStr("")
    duffel_base_url: HttpUrl
    # Live tokens book real tickets paid from the real Duffel balance.
    allow_live_duffel: bool = False

    # Where password-reset links point.
    frontend_url: HttpUrl = HttpUrl("http://localhost:3000")

    redis_host: str
    redis_port: int

    @property
    def duffel_live_token(self) -> bool:
        token = self.duffel_access_token.get_secret_value().strip()
        return bool(token) and not token.startswith("duffel_test_")


@lru_cache
def get_settings() -> Settings:
    # Environment variables take precedence over the local .env file.
    load_dotenv(ENV_FILE)
    return Settings(
        database_url=os.getenv("DATABASE_URL"),
        secret_key=os.getenv("SECRET_KEY"),
        algorithm=os.getenv("ALGORITHM"),
        access_token_expire_minutes=os.getenv("ACCESS_TOKEN_EXPIRE"),
        mail_username=os.getenv("MAIL_USERNAME"),
        mail_password=os.getenv("MAIL_PASSWORD"),
        mail_from=os.getenv("MAIL_FROM_NAME"),
        mail_server=os.getenv("MAIL_SERVER"),
        mail_port=os.getenv("MAIL_PORT"),
        duffel_access_token=os.getenv("DUFFEL_ACCESS_TOKEN", ""),
        duffel_base_url=os.getenv("DUFFEL_BASE_URL"),
        allow_live_duffel=os.getenv("ALLOW_LIVE_DUFFEL", "false"),
        frontend_url=os.getenv("FRONTEND_URL", "http://localhost:3000"),
        redis_host=os.getenv("REDIS_HOST", "localhost"),
        redis_port=os.getenv("REDIS_PORT", "6379"),
    )


def get_cors_origins() -> list[str]:
    """Browser origins allowed to call the API directly, from CORS_ORIGINS.

    Read on its own (not via Settings) because middleware is added when the app
    is imported, and importing must not require the full configuration. The
    Next.js frontend proxies through its own server, so it needn't be listed.
    """
    load_dotenv(ENV_FILE)
    raw = os.getenv("CORS_ORIGINS", "")
    return [origin.strip() for origin in raw.split(",") if origin.strip()]
